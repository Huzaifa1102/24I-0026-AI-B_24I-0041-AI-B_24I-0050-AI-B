"""Fault injection for Module B and the validation layer (Section 7.2): each
test plants one deliberate fault and shows that the test suite fails on it."""

import heapq
import unittest
from unittest import mock

from src import routing, validation
from tests import test_loader, test_routing


def suite_fails(test_class, module, faults):
    """Runs a test class with the faults applied; True if any test fails."""
    result = unittest.TestResult()
    with mock.patch.multiple(module, **faults):
        unittest.defaultTestLoader.loadTestsFromTestCase(test_class).run(result)
    return not result.wasSuccessful()


def bfs_descending(adj, source, ops=None):
    """Fault: wrong tie rule, neighbours visited in descending id."""
    parent = [None] * len(adj)
    parent[source] = -1
    queue, head = [source], 0
    while head < len(queue):
        u = queue[head]
        head += 1
        for v, _ in reversed(adj[u]):
            if parent[v] is None:
                parent[v] = u
                queue.append(v)
    return parent


def dijkstra_source_penalty(adj, penalties, source, ops=None):
    """Fault: the penalty is charged for the location left, not the one reached."""
    cost = [float("inf")] * len(adj)
    parent = [None] * len(adj)
    cost[source], parent[source] = 0, -1
    heap = [(0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d != cost[u]:
            continue
        for v, minutes in adj[u]:
            if d + minutes + penalties[u] < cost[v]:
                cost[v], parent[v] = d + minutes + penalties[u], u
                heapq.heappush(heap, (cost[v], v))
    return cost, parent


def network_check_without_road_ends(locations, roads, waves=(), targets=()):
    """Fault: a missing validation check, roads may join locations that do not exist."""
    return [p for p in ORIGINAL_CHECK(locations, roads, waves, targets) if not p.startswith("roads ends")]


ORIGINAL_CHECK = validation.check_network


class FaultInjection(unittest.TestCase):
    def test_the_clean_code_passes(self):
        for cls in (test_routing.HandMade, test_routing.AgainstBellmanFord, test_loader.Validation):
            result = unittest.TestResult()
            unittest.defaultTestLoader.loadTestsFromTestCase(cls).run(result)
            self.assertTrue(result.wasSuccessful(), cls.__name__)

    def test_wrong_tie_rule_is_caught(self):
        self.assertTrue(suite_fails(test_routing.HandMade, routing, {"fewest_roads": bfs_descending}))

    def test_wrong_cost_of_a_step_is_caught(self):
        self.assertTrue(suite_fails(test_routing.AgainstBellmanFord, routing,
                                    {"cheapest_costs": dijkstra_source_penalty}))

    def test_missing_validation_check_is_caught(self):
        self.assertTrue(suite_fails(test_loader.Validation, validation,
                                    {"check_network": network_check_without_road_ends}))


if __name__ == "__main__":
    unittest.main()
