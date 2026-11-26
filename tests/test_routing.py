"""Module B tests: hand-made maps, a simpler exact method (Bellman-Ford) as
reference, invariants of every route, and the trap-48 cases of the master."""

import os
import random
import unittest

from src import loader, routing

HAVE_DATA = os.path.exists(os.path.join(loader.DEFAULT_DIR, "cases.csv"))


def bellman_ford(V, roads, penalties, source, closed=()):
    """Reference: relax every directed step V - 1 times, O(VE)."""
    INF = float("inf")
    cost = [INF] * V
    cost[source] = 0
    steps = []
    for no, u, v, minutes, _ in roads:
        if no not in closed:
            steps += [(u, v, minutes + penalties[v]), (v, u, minutes + penalties[u])]
    for _ in range(V - 1):
        changed = False
        for u, v, w in steps:
            if cost[u] + w < cost[v]:
                cost[v] = cost[u] + w
                changed = True
        if not changed:
            break
    return cost


def check_route(test, result, roads, penalties, closed, source, target):
    """Invariants: the route starts and ends right, uses only open roads, and
    its recomputed cost equals the reported cost."""
    open_steps = {}
    for no, u, v, minutes, _ in roads:
        if no not in closed:
            open_steps[(u, v)] = open_steps[(v, u)] = minutes
    cost, route = result["cheapest"]
    test.assertEqual((route[0], route[-1]), (source, target))
    total = 0
    for u, v in zip(route, route[1:]):
        test.assertIn((u, v), open_steps)
        total += open_steps[(u, v)] + penalties[v]
    test.assertEqual(total, cost)
    test.assertGreaterEqual(result["fewest"][2], cost)


def random_map(rng, V, extra):
    pairs = {(rng.randrange(v), v) for v in range(1, V)}
    while len(pairs) < min(V - 1 + extra, V * (V - 1) // 2):
        u, v = rng.randrange(V), rng.randrange(V)
        if u != v:
            pairs.add((min(u, v), max(u, v)))
    locations = [(0, "D", 0)] + [(i, "J", rng.choice((0, 1, 2, 4, 6))) for i in range(1, V)]
    roads = [(no, u, v, rng.randint(1, 60), 1) for no, (u, v) in enumerate(sorted(pairs))]
    return locations, roads


class HandMade(unittest.TestCase):
    #   0 --10-- 1 --10-- 2 --1-- 3      penalty of 2 is 5
    #   0 -------50------ 2
    LOCS = [(0, "D", 0), (1, "J", 0), (2, "H", 5), (3, "S", 0)]
    ROADS = [(0, 0, 1, 10, 1), (1, 1, 2, 10, 1), (2, 0, 2, 50, 1), (3, 2, 3, 1, 1)]

    def test_cheapest_avoids_the_direct_road(self):
        r = routing.plan(self.LOCS, self.ROADS, 0, 2)
        self.assertEqual(r["cheapest"], (25, [0, 1, 2]))
        self.assertEqual(r["fewest"], (1, [0, 2], 55))

    def test_closed_road_is_not_used(self):
        r = routing.plan(self.LOCS, self.ROADS, 0, 2, closed={0})
        self.assertEqual(r["cheapest"], (55, [0, 2]))

    def test_unreachable_target_gives_no_route(self):
        r = routing.plan(self.LOCS, self.ROADS, 0, 3, closed={1, 2})
        self.assertIsNone(r["cheapest"])
        self.assertIsNone(r["fewest"])
        self.assertEqual(r["reachable"], [0, 1])

    def test_penalty_belongs_to_the_destination(self):
        there = routing.plan(self.LOCS, self.ROADS, 1, 2)["cheapest"][0]
        back = routing.plan(self.LOCS, self.ROADS, 2, 1)["cheapest"][0]
        self.assertEqual((there, back), (15, 10))

    def test_fewest_roads_visits_neighbours_in_ascending_id(self):
        locs = [(i, "J", 0) for i in range(4)]
        roads = [(0, 0, 2, 1, 1), (1, 0, 1, 1, 1), (2, 1, 3, 1, 1), (3, 2, 3, 1, 1)]
        self.assertEqual(routing.plan(locs, roads, 0, 3)["fewest"][1], [0, 1, 3])

    def test_source_is_target(self):
        r = routing.plan(self.LOCS, self.ROADS, 2, 2)
        self.assertEqual(r["cheapest"], (0, [2]))
        self.assertEqual(r["fewest"], (0, [2], 0))


class AgainstBellmanFord(unittest.TestCase):
    def test_random_maps_with_closures(self):
        rng = random.Random(21)
        for _ in range(60):
            V = rng.randint(2, 40)
            locations, roads = random_map(rng, V, rng.randint(0, 2 * V))
            closed = set(rng.sample(range(len(roads)), rng.randint(0, len(roads) // 3)))
            penalties = [p for _, _, p in locations]
            reference = bellman_ford(V, roads, penalties, 0, closed)
            cost, _ = routing.cheapest_costs(routing.build_adjacency(V, roads, closed), penalties, 0)
            self.assertEqual(cost, reference)
            for target in range(V):
                r = routing.plan(locations, roads, 0, target, closed)
                if reference[target] == float("inf"):
                    self.assertIsNone(r["cheapest"])
                else:
                    check_route(self, r, roads, penalties, closed, 0, target)


@unittest.skipUnless(HAVE_DATA, "master dataset not in data/master")
class MasterData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = loader.case_index()

    def test_sample_cases_under_closures(self):
        ids = loader.sample(self.index, "M", 15)
        cases = loader.load_cases(ids, ["locations", "roads", "waves"], index=self.index)
        for case in cases.values():
            locs, roads = case.table("locations"), case.table("roads")
            penalties = [p for _, _, p in locs]
            closed = {no for _, no in case.table("waves")}
            reference = bellman_ford(len(locs), roads, penalties, 0, closed)
            for t in (case.info["target_0"], case.info["target_1"], case.info["target_2"]):
                r = routing.plan(locs, roads, 0, t, closed)
                if reference[t] == float("inf"):
                    self.assertIsNone(r["cheapest"], case.id)
                else:
                    check_route(self, r, roads, penalties, closed, 0, t)
                    self.assertEqual(r["cheapest"][0], reference[t], case.id)

    def test_trap_48_fewest_roads_is_a_poor_guide(self):
        ids = [i["case_id"] for i in self.index if i["case_no"] == 48]
        cases = loader.load_cases(ids, ["locations", "roads"], index=self.index)
        for case in cases.values():
            locs, roads = case.table("locations"), case.table("roads")
            worst = 0
            for i in range(3):
                r = routing.plan(locs, roads, 0, case.info[f"target_{i}"])
                worst = max(worst, r["fewest"][2] / r["cheapest"][0])
            self.assertGreaterEqual(worst, 1.5, case.id)


if __name__ == "__main__":
    unittest.main()
