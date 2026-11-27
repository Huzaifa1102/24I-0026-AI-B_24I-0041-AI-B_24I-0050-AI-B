"""Module C tests: touching windows, exhaustive search as reference on small
random inputs, and the window claims of every tier-S master case."""

import os
import random
import unittest
from itertools import combinations

from src import loader, scheduling

HAVE_DATA = os.path.exists(os.path.join(loader.DEFAULT_DIR, "cases.csv"))


def compatible(ws):
    return all(a[2] <= b[1] or b[2] <= a[1] for a, b in combinations(ws, 2))


def exhaustive(windows):
    """Reference: (most windows, most value) over every compatible subset."""
    count = value = 0
    for k in range(len(windows) + 1):
        for subset in combinations(windows, k):
            if compatible(subset):
                count = max(count, k)
                value = max(value, sum(w[3] for w in subset))
    return count, value


def check_choice(test, windows, chosen):
    """Invariants: distinct real windows, pairwise compatible."""
    by_id = {w[0]: w for w in windows}
    test.assertEqual(len(set(chosen)), len(chosen))
    test.assertTrue(compatible([by_id[i] for i in chosen]))


class HandMade(unittest.TestCase):
    def test_touching_windows_are_compatible(self):
        ws = [(1, 0, 10, 5), (2, 10, 20, 5), (3, 20, 30, 5)]
        self.assertEqual(scheduling.most_windows(ws), [1, 2, 3])
        self.assertEqual(scheduling.best_value(ws), (15, [1, 2, 3]))

    def test_one_long_valuable_window_beats_many_short_ones(self):
        ws = [(1, 0, 100, 50), (2, 0, 10, 5), (3, 10, 20, 5), (4, 20, 30, 5)]
        self.assertEqual(scheduling.most_windows(ws), [2, 3, 4])
        self.assertEqual(scheduling.best_value(ws), (50, [1]))

    def test_value_first_baseline_can_lose(self):
        ws = [(1, 0, 30, 10), (2, 0, 15, 9), (3, 15, 30, 9)]
        self.assertEqual(scheduling.value_first(ws), (10, [1]))
        self.assertEqual(scheduling.best_value(ws), (18, [2, 3]))

    def test_no_windows(self):
        self.assertEqual(scheduling.most_windows([]), [])
        self.assertEqual(scheduling.best_value([]), (0, []))


class AgainstExhaustive(unittest.TestCase):
    def test_random_small_inputs(self):
        rng = random.Random(21)
        for _ in range(200):
            ws = []
            for i in range(rng.randint(0, 11)):
                start = rng.randint(0, 100)
                ws.append((i + 1, start, start + rng.randint(5, 40), rng.randint(1, 100)))
            count, value = exhaustive(ws)
            most = scheduling.most_windows(ws)
            self.assertEqual(len(most), count)
            check_choice(self, ws, most)
            v, chosen = scheduling.best_value(ws)
            self.assertEqual(v, value)
            check_choice(self, ws, chosen)
            self.assertEqual(sum(w[3] for w in ws if w[0] in chosen), v)
            b, b_chosen = scheduling.value_first(ws)
            check_choice(self, ws, b_chosen)
            self.assertLessEqual(b, value)


@unittest.skipUnless(HAVE_DATA, "master dataset not in data/master")
class MasterData(unittest.TestCase):
    def test_window_claims_of_every_tier_s_case(self):
        index = loader.case_index()
        ids = [i["case_id"] for i in index if i["tier"] == "S"]
        for case in loader.load_cases(ids, ["windows", "claims"], index=index).values():
            ws = case.table("windows")
            claims = case.table("claims")[0]
            self.assertEqual(len(scheduling.most_windows(ws)), claims[1], case.id)
            self.assertEqual(scheduling.best_value(ws)[0], claims[2], case.id)


if __name__ == "__main__":
    unittest.main()
