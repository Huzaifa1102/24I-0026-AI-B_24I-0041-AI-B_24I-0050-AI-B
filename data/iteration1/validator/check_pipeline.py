"""Pipeline and ration checks: matrix dimensions and drum prices (V2, V3),
claim drum_opt (V5), and the rations with their planted selection (V2, V3, V6)."""

import spec


def check(case, fail):
    dims = case.sheets["pipeline_dims"]
    if [d[0] for d in dims] != list(range(len(dims))):
        fail("V3", "pipeline_dims: idx must run 0, 1, ..., n")
    lo, hi = spec.size_range(case.no, "stages")
    if not lo <= len(dims) - 1 <= hi:
        fail("V2", f"pipeline_dims: {len(dims) - 1} stages, allowed {lo} to {hi}")
    if any(not 2 <= d <= 100 for _, d in dims):
        fail("V2", "pipeline_dims: a dimension is outside 2 to 100")

    prices = case.sheets["drum_prices"]
    L = len(prices)
    if [p[0] for p in prices] != list(range(1, L + 1)):
        fail("V3", "drum_prices: length must run 1, 2, ..., L")
    lo, hi = spec.size_range(case.no, "drum")
    if not lo <= L <= hi:
        fail("V2", f"drum_prices: drum length {L}, allowed {lo} to {hi}")
    if any(not 1 <= p <= 500 for _, p in prices):
        fail("V2", "drum_prices: a price is outside 1 to 500")
    if L and all(p == j * prices[0][1] for j, p in prices):
        fail("V2", "drum_prices: every price is proportional to its length")
    if case.tier == "S" and case.claim("drum_opt") != best_cut([p for _, p in prices]):
        fail("V5", f"claims: drum_opt {case.claim('drum_opt')} but the best cut is {best_cut([p for _, p in prices])}")

    check_rations(case, fail)


def best_cut(prices):
    """Rod cutting: best[j] = max over the first piece i of price(i) + best[j - i]."""
    best = [0] * (len(prices) + 1)
    for j in range(1, len(prices) + 1):
        best[j] = max(prices[i - 1] + best[j - i] for i in range(1, j + 1))
    return best[-1]


def check_rations(case, fail):
    rations = case.sheets["rations"]
    n = len(rations)
    lo, hi = spec.size_range(case.no, "rations")
    if not lo <= n <= hi:
        fail("V2", f"rations: {n} quantities, allowed {lo} to {hi}")
    if [r[0] for r in rations] != list(range(n)):
        fail("V3", "rations: item must run 0, 1, ..., n - 1")
    for item, value, planted in rations:
        if not 1 <= value <= 1000 or planted not in (0, 1):
            fail("V2", f"rations: item {item} has value {value} and planted {planted}")
    target = case.row["rations_target"]
    chosen = sum(value for _, value, planted in rations if planted == 1)
    if target <= 0 or chosen != target:
        fail("V6", f"rations: the planted values add up to {chosen}, but rations_target is {target}")
