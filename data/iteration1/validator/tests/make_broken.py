"""Writes the validator's test copies from cases.xlsx: two valid cases
(valid_*.xlsx) and each of them broken in several different ways
(broken_*.xlsx). Every copy holds one case on all 20 sheets.

    python validator/tests/make_broken.py cases.xlsx
"""

import os
import sys

from openpyxl import Workbook, load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import spec  # noqa: E402

SMALL_CASE, TRAP_CASE = "21-02", "21-47"


def col(sheet, name):
    return spec.SHEETS[sheet].index(name)


# --- ways to break case 21-02 (tier S, Coastal Cyclone) -------------------

def roads_header(d, h):
    """V1: a header is renamed."""
    h["roads"] = ["mins" if c == "minutes" else c for c in h["roads"]]


def crate_too_heavy(d, h):
    """V2: a crate weighs 25 kg (allowed 1 to 20)."""
    d["crates"][0][col("crates", "weight")] = 25


def wave_missing_road(d, h):
    """V3: a wave closes a road that does not exist."""
    d["waves"][0][col("waves", "road_no")] = len(d["roads"]) + 7


def isolated_location(d, h):
    """V4: every road of the last location is removed, so the network is not
    connected (road numbers and waves are renumbered to stay consistent)."""
    last = len(d["locations"]) - 1
    keep = [r for r in d["roads"] if last not in (r[col("roads", "u")], r[col("roads", "v")])]
    new_no = {}
    for i, r in enumerate(keep):
        new_no[r[col("roads", "road_no")]] = i
        r[col("roads", "road_no")] = i
    d["roads"] = keep
    d["waves"] = [[w[0], w[1], new_no[w[2]]] for w in d["waves"] if w[2] in new_no]


def wrong_pattern_count(d, h):
    """V5: a pattern count is off by one."""
    d["radio_patterns"][0][col("radio_patterns", "count")] += 1


def wrong_cargo_claim(d, h):
    """V5: the claimed best load is one more than the true optimum."""
    d["claims"][0][col("claims", "cargo_opt")] += 1


def wrong_tour_length(d, h):
    """V6: tour_length does not match the planted tour."""
    d["cases"][0][col("cases", "tour_length")] += 1


def too_few_shelters(d, h):
    """V7: all shelters but one become hospitals, so shelters fall below 25%."""
    shelters = [r for r in d["locations"] if r[col("locations", "type")] == "S"]
    for r in shelters[1:]:
        r[col("locations", "type")] = "H"


# --- ways to break case 21-47 (tier X, best-looking-crate trap) -----------

def duplicate_crate_id(d, h):
    """V3: two crates share crate_id 1."""
    d["crates"][1][col("crates", "crate_id")] = 1


def edit_bound_too_small(d, h):
    """V5: edit_bound 0 is below the true edit distance."""
    d["cases"][0][col("cases", "edit_bound")] = 0


def assignment_breaks_rule(d, h):
    """V6: the planted switches are set so that rule 0 has no true condition."""
    lits = d["safety_rules"][0][col("safety_rules", "lit_1"):]
    wrong = {abs(lit): 0 if lit > 0 else 1 for lit in lits}
    for r in d["safety_planted"]:
        if r[col("safety_planted", "switch")] in wrong:
            r[col("safety_planted", "value")] = wrong[r[col("safety_planted", "switch")]]


def cover_misses_edge(d, h):
    """V6: a cover node is swapped for a node outside the cover, leaving one
    of its edges untouched."""
    n = d["cases"][0][col("cases", "sensor_nodes")]
    cover = {r[1] for r in d["sensor_cover"]}
    u, v = next((r[1], r[2]) for r in d["sensor_edges"] if (r[1] in cover) != (r[2] in cover))
    inside, outside = (u, v) if u in cover else (v, u)
    swap = next(z for z in range(n) if z not in cover and z != outside)
    d["sensor_cover"] = sorted(([r[0], swap if r[1] == inside else r[1]] for r in d["sensor_cover"]),
                               key=lambda r: r[1])


def trap_no_longer_hostile(d, h):
    """V8: the light decoy crate becomes a heavy cheap crate, so the ratio
    greedy now takes the two heavy crates and is optimal."""
    decoy = next(r for r in d["crates"] if r[col("crates", "weight")] == 1)
    decoy[col("crates", "weight")], decoy[col("crates", "value")] = 20, 10


def tick_goes_down(d, h):
    """V2: one alarm arrives earlier than the alarm before it."""
    alarms = d["incidents"]
    j = next(i for i in range(len(alarms) // 2, len(alarms) - 2) if alarms[i][2] > 0)
    alarms[j + 1][2] = alarms[j][2] - 1


BREAKS = {
    SMALL_CASE: [roads_header, crate_too_heavy, wave_missing_road, isolated_location,
                 wrong_pattern_count, wrong_cargo_claim, wrong_tour_length, too_few_shelters],
    TRAP_CASE: [duplicate_crate_id, tick_goes_down, edit_bound_too_small, assignment_breaks_rule,
                cover_misses_edge, trap_no_longer_hostile],
}


def read_cases(path, case_ids):
    wb = load_workbook(path, read_only=True)
    data = {cid: {} for cid in case_ids}
    for name in spec.SHEETS:
        rows = list(wb[name].iter_rows(values_only=True))[1:]
        for cid in case_ids:
            data[cid][name] = [list(r) for r in rows if r[0] == cid]
    return data


def write_copy(path, data, headers):
    wb = Workbook(write_only=True)
    for name in spec.SHEETS:
        ws = wb.create_sheet(name)
        ws.append(headers[name])
        for row in data[name]:
            ws.append(row)
    wb.save(path)


def main():
    source = sys.argv[1] if len(sys.argv) > 1 else "cases.xlsx"
    original = read_cases(source, list(BREAKS))
    for case_id, breaks in BREAKS.items():
        write_copy(os.path.join(HERE, f"valid_{case_id}.xlsx"), original[case_id], spec.SHEETS)
        for number, broken in enumerate(breaks, start=1):
            data = {name: [row[:] for row in rows] for name, rows in original[case_id].items()}
            headers = {name: cols[:] for name, cols in spec.SHEETS.items()}
            broken(data, headers)
            name = f"broken_{case_id}_{number}_{broken.__name__}.xlsx"
            write_copy(os.path.join(HERE, name), data, headers)
            print(f"{name}: {' '.join(broken.__doc__.split())}")


if __name__ == "__main__":
    main()
