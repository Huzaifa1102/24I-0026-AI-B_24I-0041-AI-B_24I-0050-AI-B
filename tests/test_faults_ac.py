"""Fault injection for Modules A and C (Section 7.2): each test plants one
deliberate fault and shows that the test suite fails on it."""

import unittest
from unittest import mock

from src import inventory, scheduling
from tests import test_inventory, test_scheduling


def suite_fails(test_class, module, faults):
    """Runs a test class with the faults applied; True if any test fails."""
    result = unittest.TestResult()
    with mock.patch.multiple(module, **faults):
        unittest.defaultTestLoader.loadTestsFromTestCase(test_class).run(result)
    return not result.wasSuccessful()


def dp_wrong_boundary(crates, capacity, ops=None):
    """Fault: wrong boundary, a crate is never placed in a capacity equal to its weight."""
    best = [0] * (capacity + 1)
    for _, weight, value in crates:
        for c in range(capacity, weight, -1):
            best[c] = max(best[c], best[c - weight] + value)
    return best[capacity], []


def touching_not_allowed(windows, ops=None):
    """Fault: wrong boundary, touching windows treated as overlapping."""
    chosen, last = [], None
    for wid, start, finish, _ in sorted(windows, key=lambda w: (w[2], w[0])):
        if last is None or start > last:
            chosen.append(wid)
            last = finish
    return chosen


class FaultInjection(unittest.TestCase):
    def test_the_clean_code_passes(self):
        for cls in (test_inventory.HandMade, test_inventory.AgainstExhaustive,
                    test_scheduling.HandMade, test_scheduling.AgainstExhaustive):
            result = unittest.TestResult()
            unittest.defaultTestLoader.loadTestsFromTestCase(cls).run(result)
            self.assertTrue(result.wasSuccessful(), cls.__name__)

    def test_wrong_dp_boundary_is_caught(self):
        self.assertTrue(suite_fails(test_inventory.AgainstExhaustive, inventory, {"best_load": dp_wrong_boundary}))

    def test_touching_windows_fault_is_caught(self):
        self.assertTrue(suite_fails(test_scheduling.HandMade, scheduling, {"most_windows": touching_not_allowed}))


if __name__ == "__main__":
    unittest.main()
