"""Crate checks: crates and capacity (V2, V3), the crate signature rules (V7),
claim cargo_opt (V5), traps 46 and 47 (V8) and variety rule 1 (V7)."""

from functools import cmp_to_key

import spec


def check(case, fail):
    crates = case.sheets["crates"]
    n = len(crates)
    lo, hi = spec.size_range(case.no, "crates")
    if not lo <= n <= hi:
        fail("V2", f"crates: {n} crates, allowed {lo} to {hi}")
    if [c[0] for c in crates] != list(range(1, n + 1)):
        fail("V3", "crates: crate_id must run 1, 2, ..., n")
    for crate_id, cat, weight, value, expiry, serial in crates:
        if not (0 <= cat <= 4 and 1 <= weight <= 20 and 10 <= value <= 100
                and 0 <= expiry <= 999 and 10_000_000 <= serial <= 99_999_999):
            fail("V2", f"crates: crate {crate_id} has cat {cat}, weight {weight}, value {value}, "
                       f"expiry {expiry}, serial {serial}")
    if len({c[5] for c in crates}) != n:
        fail("V3", "crates: serials are not distinct")

    total = sum(c[2] for c in crates)
    capacity = case.row["capacity"]
    if not (capacity >= 1 and 10 * capacity >= total and 10 * capacity <= 7 * total):
        fail("V2", f"cases: capacity {capacity} must be 10% to 70% of the total weight {total}, and at least 1")

    if case.signature:
        cats = [c[1] for c in crates]
        share = {s: sum(cats.count(c) for c in group) for s, group in ((1, (0, 1)), (2, (2, 3)), (4, (4,)), (6, (1, 2)))}
        if case.scenario == 1 and 100 * share[1] < 55 * n:
            fail("V7", "Delta Flood: food and water crates (cat 0, 1) are below 55%")
        if case.scenario == 2 and 100 * share[2] < 45 * n:
            fail("V7", "Mountain Earthquake: medicine and tool crates (cat 2, 3) are below 45%")
        if case.scenario == 4 and 100 * share[4] < 10 * n:
            fail("V7", "Urban Flash Flood: rare crates (cat 4) are below 10%")
        if case.scenario == 6:
            if 100 * share[6] < 55 * n:
                fail("V7", "Outbreak Camp: medicine and water crates (cat 2, 1) are below 55%")
            if 2 * sum(c[4] <= 300 for c in crates) < n:
                fail("V7", "Outbreak Camp: fewer than half of the crates expire by hour 300")

    if case.tier == "S" and case.claim("cargo_opt") != best_load(crates, capacity):
        fail("V5", f"claims: cargo_opt {case.claim('cargo_opt')} but the best load is {best_load(crates, capacity)}")
    if case.no == 46:
        monotone = [name for name, key in FIELDS if is_monotone(crates, key)]
        if len(monotone) < 3:
            fail("V8", f"trap 46: the list is monotone only in {monotone}, needs at least 3 of the 5 fields")
    if case.no == 47:
        greedy, best = greedy_load(crates, capacity), best_load(crates, capacity)
        if 5 * greedy > 3 * best:
            fail("V8", f"trap 47: the ratio greedy reaches {greedy} of the best {best}, more than 60%")


def check_workbook(cases, fail):
    """Variety rule 1: in at least 5 tier-S cases the ratio greedy is not optimal."""
    found = sum(1 for c in cases if c.tier == "S"
                and greedy_load(c.sheets["crates"], c.row["capacity"]) < best_load(c.sheets["crates"], c.row["capacity"]))
    if found < 5:
        fail("V7", f"variety rule 1: the ratio greedy is not optimal in only {found} tier-S cases, needs 5")


def best_load(crates, capacity):
    """0/1 knapsack by dynamic programming over the capacity (an independent
    method from the generator's exhaustive search)."""
    best = [0] * (capacity + 1)
    for _, _, weight, value, _, _ in crates:
        for c in range(capacity, weight - 1, -1):
            best[c] = max(best[c], best[c - weight] + value)
    return best[capacity]


def ratio_order(a, b):
    """Value per kg descending by cross-multiplication, ties by crate_id."""
    if a[3] * b[2] != b[3] * a[2]:
        return -1 if a[3] * b[2] > b[3] * a[2] else 1
    return a[0] - b[0]


def greedy_load(crates, capacity):
    weight = value = 0
    for crate in sorted(crates, key=cmp_to_key(ratio_order)):
        if weight + crate[2] <= capacity:
            weight += crate[2]
            value += crate[3]
    return value


# The five fields of trap 46, each as a comparison of two crates.
FIELDS = [
    ("value", lambda a, b: a[3] - b[3]),
    ("weight", lambda a, b: a[2] - b[2]),
    ("expiry", lambda a, b: a[4] - b[4]),
    ("serial", lambda a, b: a[5] - b[5]),
    ("value-per-kg", lambda a, b: a[3] * b[2] - b[3] * a[2]),
]


def is_monotone(crates, compare):
    steps = [compare(a, b) for a, b in zip(crates, crates[1:])]
    return all(s <= 0 for s in steps) or all(s >= 0 for s in steps)
