"""Module A tests: hand-made loads, exhaustive search as reference on small
random inputs, the cargo_opt claims of every tier-S master case, and trap 47."""

import os
import random
import unittest
from itertools import combinations

from src import inventory, loader

HAVE_DATA = os.path.exists(os.path.join(loader.DEFAULT_DIR, "cases.csv"))


def exhaustive(crates, capacity):
    """Reference: try every subset."""
    best = 0
    for k in range(len(crates) + 1):
        for subset in combinations(crates, k):
            if sum(c[1] for c in subset) <= capacity:
                best = max(best, sum(c[2] for c in subset))
    return best


def check_load(test, crates, capacity, value, chosen):
    """Invariants: distinct real crates, within capacity, value adds up."""
    by_id = {c[0]: c for c in crates}
    test.assertEqual(len(set(chosen)), len(chosen))
    test.assertTrue(all(i in by_id for i in chosen))
    test.assertLessEqual(sum(by_id[i][1] for i in chosen), capacity)
    test.assertEqual(sum(by_id[i][2] for i in chosen), value)


class HandMade(unittest.TestCase):
    TRAP = [(1, 1, 10), (2, 20, 96), (3, 20, 100)]

    def test_dp_beats_greedy_on_the_trap(self):
        self.assertEqual(inventory.best_load(self.TRAP, 40), (196, [2, 3]))
        self.assertEqual(inventory.ratio_greedy(self.TRAP, 40), (110, [1, 3]))

    def test_capacity_zero_and_no_crates(self):
        self.assertEqual(inventory.best_load(self.TRAP, 0), (0, []))
        self.assertEqual(inventory.best_load([], 50), (0, []))
        self.assertEqual(inventory.ratio_greedy([], 50), (0, []))

    def test_crate_exactly_filling_the_truck(self):
        self.assertEqual(inventory.best_load([(1, 7, 30), (2, 3, 5)], 7), (30, [1]))

    def test_ratio_ties_go_to_the_lower_crate_id(self):
        self.assertEqual(inventory.ratio_greedy([(2, 2, 20), (1, 1, 10)], 1), (10, [1]))


class AgainstExhaustive(unittest.TestCase):
    def test_random_small_inputs(self):
        rng = random.Random(21)
        for _ in range(200):
            crates = [(i + 1, rng.randint(1, 20), rng.randint(10, 100)) for i in range(rng.randint(0, 12))]
            capacity = rng.randint(0, 80)
            value, chosen = inventory.best_load(crates, capacity)
            self.assertEqual(value, exhaustive(crates, capacity))
            check_load(self, crates, capacity, value, chosen)
            g_value, g_chosen = inventory.ratio_greedy(crates, capacity)
            check_load(self, crates, capacity, g_value, g_chosen)
            self.assertLessEqual(g_value, value)


@unittest.skipUnless(HAVE_DATA, "master dataset not in data/master")
class MasterData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = loader.case_index()

    def test_cargo_opt_claim_of_every_tier_s_case(self):
        ids = [i["case_id"] for i in self.index if i["tier"] == "S"]
        for case in loader.load_cases(ids, ["crates", "claims"], index=self.index).values():
            crates = [(r[0], r[2], r[3]) for r in case.table("crates")]
            value, chosen = inventory.best_load(crates, case.info["capacity"])
            self.assertEqual(value, case.table("claims")[0][0], case.id)
            check_load(self, crates, case.info["capacity"], value, chosen)

    def test_trap_47_greedy_reaches_at_most_60_percent(self):
        ids = [i["case_id"] for i in self.index if i["case_no"] == 47]
        for case in loader.load_cases(ids, ["crates"], index=self.index).values():
            crates = [(r[0], r[2], r[3]) for r in case.table("crates")]
            best = inventory.best_load(crates, case.info["capacity"])[0]
            greedy = inventory.ratio_greedy(crates, case.info["capacity"])[0]
            self.assertLessEqual(5 * greedy, 3 * best, case.id)


if __name__ == "__main__":
    unittest.main()
