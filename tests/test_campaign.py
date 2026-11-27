"""Integration tests of the seven-day campaign: the calendar changes, a
skipped trip, the constraint checks, and the difficult scenario on master data."""

import os
import unittest

from src import campaign, loader

HAVE_DATA = os.path.exists(os.path.join(loader.DEFAULT_DIR, "cases.csv"))


def tiny_case():
    """HQ 0 - 1 - 2 (target_0, target_2), 0 - 3 (target_1); road 2 is wave 0,
    road 0 is wave 1, so Day 3 cuts targets 2 off and Day 6 closes both."""
    info = {"case_id": "T-00", "tier": "S", "scenario": 1, "capacity": 10,
            "target_0": 2, "target_1": 3, "target_2": 2}
    case = loader.Case(info)
    case.tables = {
        "locations": [(0, "D", 0), (1, "J", 2), (2, "S", 4), (3, "H", 1)],
        "roads": [(0, 0, 1, 3, 1), (1, 1, 2, 5, 1), (2, 0, 3, 7, 1)],
        "waves": [(0, 2), (1, 0)],
        "crates": [(1, 0, 4, 10, 0, 10000001), (2, 3, 6, 20, 0, 10000002), (3, 2, 5, 15, 0, 10000003)],
        "windows": [(1, 0, 10, 5), (2, 10, 20, 5), (3, 5, 15, 9), (4, 30, 40, 1)],
        "incidents": [(1, 0, 3), (2, 0, 5), (3, 2, 1)],
    }
    return case


class Calendar(unittest.TestCase):
    def test_day_2_storm(self):
        w = campaign.world_of_day(tiny_case(), 2)
        self.assertEqual([r[3] for r in w["roads"]], [5, 8, 11])          # 3, 5, 7 x 1.5 rounded up
        self.assertEqual(w["crates"][1][2], 40)                           # tool crate worth double
        self.assertEqual(w["alarms"][0], (4, 0, 9))                       # priority-9 alarm at tick 0
        self.assertEqual(w["closed"], {2})                                # wave 0
        self.assertEqual([x[0] for x in w["windows"]], [1, 2, 4])         # window 3: 3 + 2 divisible by 5

    def test_day_4_penalties_and_day_5_medicine(self):
        self.assertEqual([p for _, _, p in campaign.world_of_day(tiny_case(), 4)["locations"]], [0, 4, 8, 1])
        w5 = campaign.world_of_day(tiny_case(), 5)
        self.assertEqual(w5["crates"][2][2], 45)                          # medicine x 3
        self.assertEqual(w5["alarms"][0], (4, 0, 10))

    def test_waves_wrap_and_the_flood_stays(self):
        self.assertEqual(campaign.world_of_day(tiny_case(), 4)["closed"], {2})   # wave 2 mod 2 = wave 0
        self.assertEqual(campaign.world_of_day(tiny_case(), 6)["closed"], {0, 2})
        self.assertEqual(campaign.world_of_day(tiny_case(), 7)["closed"], {0, 2})


class Days(unittest.TestCase):
    def test_round_trip_load_windows_and_alarms(self):
        r = campaign.run_day(tiny_case(), 1)
        self.assertTrue(r["trip"])
        self.assertEqual(r["route"], [0, 1, 2])
        self.assertEqual(r["route_cost"], (3 + 2) + (5 + 4) + (5 + 2) + (3 + 0))   # there and back
        self.assertEqual(r["load_value"], 30)                             # crates 1 and 3 fit in 10
        self.assertEqual(r["windows_available"], 3)                       # window 4: 4 + 1 divisible by 5
        self.assertEqual((r["most_windows"], r["window_value"]), (2, 10))
        self.assertTrue(all(ok for _, ok in r["checks"]))

    def test_unreachable_destination_skips_the_trip_and_the_load(self):
        r = campaign.run_day(tiny_case(), 3)                              # wave 1 closes road 0
        self.assertFalse(r["trip"])
        self.assertIsNone(r["load_value"])
        self.assertEqual(r["alarms"], 3)                                  # alarms are still handled

    def test_day_7_is_one_way_without_loading(self):
        r = campaign.run_day(tiny_case(), 7)
        self.assertFalse(r["trip"])                                       # target 2 is cut off on Day 7
        self.assertIsNone(r["load_value"])


@unittest.skipUnless(HAVE_DATA, "master dataset not in data/master")
class MasterData(unittest.TestCase):
    def test_difficult_scenario_and_a_sample_case(self):
        index = loader.case_index()
        ids = ["21-48", loader.sample(index, "M", 1)[0]]
        cases = loader.load_cases(ids, ["crates", "locations", "roads", "waves", "windows", "incidents"], index=index)
        hard = campaign.run_campaign(cases["21-48"])
        self.assertTrue(campaign.totals(hard)["all_checks"])
        day1 = hard[0]
        self.assertGreaterEqual(2 * day1["baseline_route_cost"], 3 * day1["route_cost"])
        self.assertTrue(campaign.totals(campaign.run_campaign(cases[ids[1]]))["all_checks"])


if __name__ == "__main__":
    unittest.main()
