"""Shared definitions for the LIFELINE case generator.

Holds the workbook layout (Section 3), the size ranges of every tier and the
Case object that each data module receives. Every module exposes
generate(case) and returns a dict with:
    "sheets": {sheet name: list of rows WITHOUT the leading case_id}
    "fields": {column of the cases sheet: value}
    "claims": {column of the claims sheet: value}   (tier S only)
"""

import random

# Sheet name -> header row, in the order required by Section 3.
SHEETS = {
    "cases": ["case_id", "group_seed", "case_no", "tier", "scenario", "capacity",
              "target_0", "target_1", "target_2", "edit_bound", "tour_length",
              "sensor_nodes", "sensor_k", "safety_vars", "rations_target"],
    "crates": ["case_id", "crate_id", "cat", "weight", "value", "expiry", "serial"],
    "locations": ["case_id", "loc_id", "type", "penalty"],
    "roads": ["case_id", "road_no", "u", "v", "minutes", "cable"],
    "waves": ["case_id", "wave_no", "road_no"],
    "radio_log": ["case_id", "part", "text"],
    "radio_patterns": ["case_id", "pattern_no", "pattern", "count"],
    "radio_reports": ["case_id", "report_a", "report_b"],
    "windows": ["case_id", "window_id", "start", "finish", "value"],
    "incidents": ["case_id", "alarm_id", "tick", "priority"],
    "sites": ["case_id", "site_no", "x", "y"],
    "tour": ["case_id", "step", "site_no"],
    "pipeline_dims": ["case_id", "idx", "dim"],
    "drum_prices": ["case_id", "length", "price"],
    "sensor_edges": ["case_id", "u", "v"],
    "sensor_cover": ["case_id", "node"],
    "safety_rules": ["case_id", "rule_no", "lit_1", "lit_2", "lit_3"],
    "safety_planted": ["case_id", "switch", "value"],
    "rations": ["case_id", "item", "value", "planted"],
    "claims": ["case_id", "cargo_opt", "window_count_opt", "window_value_opt",
               "drum_opt", "tour_opt", "cover_min"],
}

# Ranges by tier (Section 3). Tier X uses the tier-L ranges.
RANGES = {
    "crates":    {"S": (8, 20),    "M": (40, 200),     "L": (500, 1500)},
    "locations": {"S": (6, 12),    "M": (30, 150),     "L": (500, 2000)},
    "waves":     {"S": (2, 5),     "M": (2, 5),        "L": (2, 5)},
    "log":       {"S": (200, 500), "M": (2000, 10000), "L": (20000, 100000)},
    "report":    {"S": (10, 30),   "M": (30, 150),     "L": (200, 1000)},
    "windows":   {"S": (8, 20),    "M": (50, 300),     "L": (1000, 3000)},
    "alarms":    {"S": (10, 40),   "M": (200, 1000),   "L": (2000, 5000)},
    "sites":     {"S": (5, 9),     "M": (10, 16),      "L": (200, 500)},
    "stages":    {"S": (4, 8),     "M": (15, 60),      "L": (100, 300)},
    "drum":      {"S": (5, 14),    "M": (40, 200),     "L": (500, 2000)},
    "sensors":   {"S": (6, 14),    "M": (20, 40),      "L": (100, 400)},
    "switches":  {"S": (6, 15),    "M": (20, 50),      "L": (20, 50)},
    "rations":   {"S": (8, 20),    "M": (24, 40),      "L": (50, 100)},
}

# Trap cases (Section 2) that replace one tier-L range.
TRAP_RANGES = {
    (46, "crates"): (1500, 3000),
    (47, "crates"): (12, 60),
    (48, "locations"): (1500, 3000),
    (49, "log"): (50000, 100000),
}

NUM_CASES = 50


def tier_of(case_no):
    if case_no <= 19:
        return "S"
    if case_no <= 39:
        return "M"
    if case_no <= 45:
        return "L"
    return "X"


def scenario_of(case_no):
    return case_no % 6 + 1


class Case:
    """Identity of one case and its random streams."""

    def __init__(self, seed, case_no):
        self.seed = seed
        self.case_no = case_no
        self.case_id = f"{seed}-{case_no:02d}"
        self.tier = tier_of(case_no)
        self.scenario = scenario_of(case_no)
        # Signature rules hold on cases 0 to 45; the trap cases waive them.
        self.signature = self.tier != "X"

    def rng(self, module):
        """A separate random stream per module, derived only from the group
        seed and the case number, so one module never shifts another."""
        return random.Random(f"{self.seed}-{self.case_no}-{module}")

    def size_range(self, item):
        if (self.case_no, item) in TRAP_RANGES:
            return TRAP_RANGES[(self.case_no, item)]
        return RANGES[item]["L" if self.tier == "X" else self.tier]

    def size(self, item, rng):
        lo, hi = self.size_range(item)
        return rng.randint(lo, hi)
