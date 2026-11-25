"""Writes cases.xlsx: the 50 LIFELINE cases of one group.

    python generator/generate.py --seed 21 --out cases.xlsx

All randomness comes from the group seed and the case number (see
common.Case.rng), so the same command always writes the same data.
"""

import argparse
import time

import crates
import incidents
import network
import pipeline
import radio
import rations
import safety
import sensors
import tour
import windows
from common import NUM_CASES, SHEETS, Case
from writer import write_workbook

MODULES = [crates, network, radio, windows, incidents, tour, pipeline, sensors, safety, rations]


def build_case(case):
    """All rows of one case, case_id first, keyed by sheet name."""
    sheets, fields, claims = {}, {}, {}
    for module in MODULES:
        result = module.generate(case)
        for name, rows in result["sheets"].items():
            sheets[name] = [(case.case_id,) + tuple(row) for row in rows]
        fields.update(result.get("fields", {}))
        claims.update(result.get("claims", {}))
    fields.update(case_id=case.case_id, group_seed=case.seed, case_no=case.case_no,
                  tier=case.tier, scenario=case.scenario)
    sheets["cases"] = [tuple(fields[column] for column in SHEETS["cases"])]
    if case.tier == "S":
        claims["case_id"] = case.case_id
        sheets["claims"] = [tuple(claims[column] for column in SHEETS["claims"])]
    return sheets


def main():
    parser = argparse.ArgumentParser(description="Generate the LIFELINE cases workbook.")
    parser.add_argument("--seed", type=int, default=21, help="group seed (our group number)")
    parser.add_argument("--out", default="cases.xlsx", help="output workbook")
    args = parser.parse_args()

    start = time.time()
    all_rows = {name: [] for name in SHEETS}
    for case_no in range(NUM_CASES):
        case = Case(args.seed, case_no)
        for name, rows in build_case(case).items():
            all_rows[name].extend(rows)
        print(f"case {case.case_id}  tier {case.tier}  scenario {case.scenario}")
    write_workbook(args.out, all_rows)
    print(f"wrote {args.out} ({NUM_CASES} cases) in {time.time() - start:.1f} s")


if __name__ == "__main__":
    main()
