"""Crates module: the truck crates of a case and the truck capacity.

Also builds the dock-order trap (case 46) and the best-looking-crate trap
(case 47), and on tier S the exhaustive-search optimum of the load (claim
cargo_opt).
"""

from functools import cmp_to_key

FOOD, WATER, MEDICINE, TOOL, RARE = range(5)

# Weight (kg) and value range of each category: water is heavy, medicine and
# rare equipment are light and valuable.
WEIGHT = {FOOD: (4, 14), WATER: (8, 20), MEDICINE: (1, 6), TOOL: (5, 18), RARE: (1, 10)}
VALUE = {FOOD: (15, 60), WATER: (15, 60), MEDICINE: (40, 100), TOOL: (25, 80), RARE: (60, 100)}

# Signature quotas: scenario -> (main categories, minimum percent, drawn share range)
QUOTAS = {
    1: ((FOOD, WATER), 55, (0.60, 0.75)),     # Delta Flood: food and water matter most
    2: ((MEDICINE, TOOL), 45, (0.50, 0.65)),  # Earthquake: the injured need medicine and tools
    4: ((RARE,), 10, (0.12, 0.20)),           # Urban flood: rare equipment is available
    6: ((WATER, MEDICINE), 55, (0.60, 0.75)), # Outbreak: medicine and water count
}


def generate(case):
    rng = case.rng("crates")
    if case.case_no == 46:
        crates = dock_order_trap(case, rng)
        capacity = pick_capacity(crates, rng)
    elif case.case_no == 47:
        crates, capacity = best_looking_trap(rng)
    else:
        # Variety rule 1: on the even tier-S cases the ratio greedy must lose.
        needs_gap = case.tier == "S" and case.case_no % 2 == 0
        for _ in range(500):
            crates = random_crates(case, rng, case.size("crates", rng))
            capacity = pick_capacity(crates, rng)
            if not needs_gap or greedy_value(crates, capacity) < best_value(crates, capacity):
                break
        else:
            raise RuntimeError(f"{case.case_id}: no crate list where greedy loses")

    result = {"sheets": {"crates": crates}, "fields": {"capacity": capacity}}
    if case.tier == "S":
        result["claims"] = {"cargo_opt": best_value(crates, capacity)}
    return result


def categories(case, rng, n):
    if case.signature and case.scenario in QUOTAS:
        main, min_percent, (lo, hi) = QUOTAS[case.scenario]
        k = max((min_percent * n + 99) // 100, round(rng.uniform(lo, hi) * n))
        others = [c for c in range(5) if c not in main]
        cats = [rng.choice(main) for _ in range(k)] + [rng.choice(others) for _ in range(n - k)]
        rng.shuffle(cats)
        return cats
    return [rng.randrange(5) for _ in range(n)]


def random_crates(case, rng, n):
    """Rows (crate_id, cat, weight, value, expiry, serial)."""
    cats = categories(case, rng, n)
    serials = rng.sample(range(10_000_000, 100_000_000), n)
    # Outbreak camp: supplies spoil, so at least half expire by hour 300.
    early = set()
    if case.signature and case.scenario == 6:
        early = set(rng.sample(range(n), max((n + 1) // 2, round(rng.uniform(0.55, 0.7) * n))))
    crates = []
    for i, cat in enumerate(cats):
        weight = rng.randint(*WEIGHT[cat])
        value = rng.randint(*VALUE[cat])
        expiry = rng.randint(0, 300) if i in early else rng.randint(0, 999)
        crates.append((i + 1, cat, weight, value, expiry, serials[i]))
    return crates


def pick_capacity(crates, rng):
    """A truck that is too small: 25% to 50% of the total weight, kept inside
    the allowed 10% to 70% and at least 1."""
    total = sum(c[2] for c in crates)
    lo, hi = max(1, (total + 9) // 10), (7 * total) // 10
    return min(hi, max(lo, round(rng.uniform(0.25, 0.5) * total)))


def dock_order_trap(case, rng):
    """Case 46: the dock list is already sorted. Value, expiry and serial are
    non-decreasing and weight is non-increasing, so value per kg is
    non-decreasing too: all five fields are monotone."""
    rows = random_crates(case, rng, case.size("crates", rng))
    cats = [r[1] for r in rows]
    weights = sorted((r[2] for r in rows), reverse=True)
    values = sorted(r[3] for r in rows)
    expiries = sorted(r[4] for r in rows)
    serials = sorted(r[5] for r in rows)
    return [(i + 1, cats[i], weights[i], values[i], expiries[i], serials[i])
            for i in range(len(rows))]


def best_looking_trap(rng):
    """Case 47: one light crate has the best value per kg. Greedy by ratio
    takes it, then one heavy crate, and the 19 kg left fit nothing, while the
    optimum is the two heavy crates that fill the 40 kg exactly
    (greedy <= 12 + 100 against an optimum >= 192, so at most 59%).
    n <= 20 keeps the capacity 40 above 10% of the total weight."""
    n = rng.randint(12, 20)
    specs = [(1, rng.randint(10, 12))]                          # the decoy
    specs += [(20, rng.randint(96, 100)) for _ in range(2)]     # the right pair
    specs += [(20, rng.randint(10, 90)) for _ in range(n - 3)]  # heavy fillers
    rng.shuffle(specs)
    serials = rng.sample(range(10_000_000, 100_000_000), n)
    crates = [(i + 1, rng.choice((WATER, MEDICINE)), w, v, rng.randint(0, 999), serials[i])
              for i, (w, v) in enumerate(specs)]
    capacity = 40
    if 5 * greedy_value(crates, capacity) > 3 * best_value(crates, capacity):
        raise RuntimeError("case 47: greedy reaches more than 60%")
    return crates, capacity


def by_ratio(a, b):
    """Value per kg descending, compared exactly by cross-multiplication;
    ties by crate_id ascending."""
    left, right = a[3] * b[2], b[3] * a[2]
    if left != right:
        return -1 if left > right else 1
    return -1 if a[0] < b[0] else 1


def greedy_value(crates, capacity):
    """Take crates in ratio order and skip those that do not fit."""
    total_weight = total_value = 0
    for crate in sorted(crates, key=cmp_to_key(by_ratio)):
        if total_weight + crate[2] <= capacity:
            total_weight += crate[2]
            total_value += crate[3]
    return total_value


def best_value(crates, capacity):
    """Exhaustive search: every subset of crates that fits is visited once
    (subsets that are already too heavy are not extended)."""
    items = [(c[2], c[3]) for c in crates]
    best = 0

    def search(i, weight, value):
        nonlocal best
        if i == len(items):
            best = max(best, value)
            return
        search(i + 1, weight, value)
        w, v = items[i]
        if weight + w <= capacity:
            search(i + 1, weight + w, value + v)

    search(0, 0, 0)
    return best
