"""Fault injection for Module D and the heap (Section 7.2): each test plants
one deliberate fault and shows that the test suite fails on it."""

import unittest
from unittest import mock

from src import emergency
from src.heap import BinaryHeap
from tests import test_emergency


def suite_fails(test_class, target, faults):
    """Runs a test class with the faults applied; True if any test fails."""
    result = unittest.TestResult()
    with mock.patch.multiple(target, **faults):
        unittest.defaultTestLoader.loadTestsFromTestCase(test_class).run(result)
    return not result.wasSuccessful()


def urgency_latest_first(alarm):
    """Fault: wrong tie rule, among equal priorities the latest alarm goes first."""
    alarm_id, tick, priority = alarm
    return (-priority, -alarm_id)


def pop_without_sift(self):
    """Fault: the heap forgets to restore its order after a pop."""
    a = self._a
    if not a:
        raise IndexError("pop from an empty heap")
    top, last = a[0], a.pop()
    if a:
        a[0] = last
    return top


def release_without_arrival_check(alarms, ops=None):
    """Fault: a missing check, every alarm is treated as present from tick 0."""
    early = [(a[0], 0, a[2]) for a in alarms]
    return [(t, aid) for t, aid in emergency.release_sorted_list(early)]


class FaultInjection(unittest.TestCase):
    def test_the_clean_code_passes(self):
        for cls in (test_emergency.Heap, test_emergency.HandMade, test_emergency.AgainstBruteForce):
            result = unittest.TestResult()
            unittest.defaultTestLoader.loadTestsFromTestCase(cls).run(result)
            self.assertTrue(result.wasSuccessful(), cls.__name__)

    def test_wrong_tie_rule_is_caught(self):
        self.assertTrue(suite_fails(test_emergency.HandMade, emergency, {"urgency": urgency_latest_first}))

    def test_broken_heap_is_caught(self):
        self.assertTrue(suite_fails(test_emergency.Heap, BinaryHeap, {"pop": pop_without_sift}))

    def test_missing_arrival_check_is_caught(self):
        self.assertTrue(suite_fails(test_emergency.AgainstBruteForce, emergency,
                                    {"release_heap": release_without_arrival_check}))


if __name__ == "__main__":
    unittest.main()
