"""Loader and validation-layer tests: malformed inputs are rejected, valid
inputs pass, and the master dataset loads as recorded in data/README.md."""

import os
import unittest

from src import loader, validation

HAVE_DATA = os.path.exists(os.path.join(loader.DEFAULT_DIR, "cases.csv"))


class Validation(unittest.TestCase):
    def test_valid_inputs_pass(self):
        self.assertEqual(validation.check_crates([(1, 0, 5, 10, 3, 12345678)], 10), [])
        self.assertEqual(validation.check_network([(0, "D", 0), (1, "S", 2)], [(0, 0, 1, 5, 9)], [(0, 0)], [1]), [])
        self.assertEqual(validation.check_windows([(1, 0, 10, 5)]), [])
        self.assertEqual(validation.check_incidents([(1, 0, 3), (2, 0, 9), (3, 4, 1)]), [])

    def test_malformed_inputs_are_rejected(self):
        self.assertTrue(validation.check_crates([(1, 0, 0, 10, 3, 1)], 10))         # weight 0
        self.assertTrue(validation.check_crates([(1, 0, 5, 10, 3, 1)], -1))         # negative capacity
        self.assertTrue(validation.check_crates([(1, 0, "5", 10, 3, 1)], 10))       # text in a number
        self.assertTrue(validation.check_network([(0, "D", 0)], [(0, 0, 3, 5, 1)]))  # road end missing
        self.assertTrue(validation.check_network([(0, "D", 0), (1, "J", 0)], [(0, 0, 1, 5, 1)], [(0, 7)]))
        self.assertTrue(validation.check_windows([(1, 10, 10, 5)]))                  # finish = start
        self.assertTrue(validation.check_incidents([(1, 5, 3), (2, 4, 3)]))          # tick goes down
        self.assertTrue(validation.check_incidents([(1, 0, 11)]))                    # priority 11

    def test_require_raises(self):
        with self.assertRaises(validation.InvalidInput):
            validation.require(validation.check_windows([(1, 5, 2, 1)]))


@unittest.skipUnless(HAVE_DATA, "master dataset not in data/master")
class MasterData(unittest.TestCase):
    def test_checksums_match(self):
        self.assertEqual(loader.verify(), [])

    def test_case_counts_and_samples(self):
        index = loader.case_index()
        self.assertEqual(len(index), 3622)
        tiers = [i["tier"] for i in index]
        self.assertEqual([tiers.count(t) for t in "SMLX"], [1429, 1461, 440, 292])
        s = loader.sample(index, "S")
        all_s = [i["case_id"] for i in index if i["tier"] == "S"]
        self.assertEqual(s[:3], [all_s[0], all_s[7], all_s[14]])
        all_l = [i["case_id"] for i in index if i["tier"] == "L"]
        self.assertEqual(loader.sample(index, "L", 2), [all_l[0], all_l[7]])

    def test_our_case_loads_completely(self):
        case = loader.load_cases(["21-02"])["21-02"]
        self.assertEqual((case.tier, case.scenario), ("S", 3))
        self.assertTrue(all(case.table(t) for t in loader.COLUMNS if t not in ("cases",)))
        self.assertEqual(validation.check_case(case), {"A": [], "B": [], "C": [], "D": []})

    def test_unknown_case_is_an_error(self):
        with self.assertRaises(loader.DataError):
            loader.load_cases(["99-99"], ["crates"])


if __name__ == "__main__":
    unittest.main()
