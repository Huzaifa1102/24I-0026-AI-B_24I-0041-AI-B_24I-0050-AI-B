"""Window and alarm checks: windows (V2, V3), the cyclone overlap rule (V7),
claims window_count_opt and window_value_opt (V5); incidents (V2, V3) and the
alarm signature rules (V7)."""

import heapq
from bisect import bisect_right
from collections import Counter

import spec


def check(case, fail):
    check_windows(case, fail)
    check_incidents(case, fail)


def check_windows(case, fail):
    ws = case.sheets["windows"]
    n = len(ws)
    lo, hi = spec.size_range(case.no, "windows")
    if not lo <= n <= hi:
        fail("V2", f"windows: {n} windows, allowed {lo} to {hi}")
    if [w[0] for w in ws] != list(range(1, n + 1)):
        fail("V3", "windows: window_id must run 1, 2, ..., n")
    for wid, start, finish, value in ws:
        if not (0 <= start < finish <= 1440 and 5 <= finish - start <= 480 and 1 <= value <= 100):
            fail("V2", f"windows: window {wid} is {start}-{finish} with value {value}")
    if n >= 8:
        starts = Counter(w[1] for w in ws)
        touching = sum(starts[w[2]] for w in ws)
        if touching < 2:
            fail("V2", f"windows: {touching} touching pairs, at least 2 are needed")

    if case.signature and case.scenario == 3 and overlapping_pairs(ws) < n:
        fail("V7", f"Coastal Cyclone: windows overlap {2 * overlapping_pairs(ws) / n:.2f} others on average, needs 2")

    if case.tier == "S":
        count, value = most_windows(ws), best_value(ws)
        if case.claim("window_count_opt") != count:
            fail("V5", f"claims: window_count_opt {case.claim('window_count_opt')} but the most windows is {count}")
        if case.claim("window_value_opt") != value:
            fail("V5", f"claims: window_value_opt {case.claim('window_value_opt')} but the best value is {value}")


def overlapping_pairs(ws):
    """Sweep in start order, keeping the finishes of windows still open.
    Touching windows (finish == start) do not overlap."""
    open_finishes, pairs = [], 0
    for _, start, finish, _ in sorted(ws, key=lambda w: w[1]):
        while open_finishes and open_finishes[0] <= start:
            heapq.heappop(open_finishes)
        pairs += len(open_finishes)
        heapq.heappush(open_finishes, finish)
    return pairs


def most_windows(ws):
    """Earliest finish first; a window may start when the last one finishes."""
    count, last = 0, 0
    for _, start, finish, _ in sorted(ws, key=lambda w: (w[2], w[0])):
        if start >= last:
            count += 1
            last = finish
    return count


def best_value(ws):
    """Weighted interval scheduling: best[j] uses the first j windows by finish."""
    ws = sorted(ws, key=lambda w: (w[2], w[0]))
    finishes = [w[2] for w in ws]
    best = [0] * (len(ws) + 1)
    for j, (_, start, _, value) in enumerate(ws, start=1):
        best[j] = max(best[j - 1], best[bisect_right(finishes, start)] + value)
    return best[-1]


def check_incidents(case, fail):
    alarms = case.sheets["incidents"]
    n = len(alarms)
    lo, hi = spec.size_range(case.no, "alarms")
    if not lo <= n <= hi:
        fail("V2", f"incidents: {n} alarms, allowed {lo} to {hi}")
    if [a[0] for a in alarms] != list(range(1, n + 1)):
        fail("V3", "incidents: alarm_id must run 1, 2, ..., n")
    if alarms and alarms[0][1] != 0:
        fail("V2", f"incidents: the first tick is {alarms[0][1]}, ticks must start at 0")
    for a, b in zip(alarms, alarms[1:]):
        if b[1] < a[1]:
            fail("V2", f"incidents: tick goes down from {a[1]} (alarm {a[0]}) to {b[1]} (alarm {b[0]})")
    if any(not 1 <= p <= 10 for _, _, p in alarms):
        fail("V2", "incidents: a priority is outside 1 to 10")
    if not alarms:
        return

    ticks = alarms[-1][1] + 1
    priorities = {p for _, _, p in alarms}
    # Tiers M and L (and tier X, which uses the tier-L rules).
    if case.tier in ("M", "L", "X"):
        if not 6 * ticks <= 5 * n <= 9 * ticks:
            fail("V2", f"incidents: {n / ticks:.2f} alarms per tick, allowed 1.2 to 1.8")
        if len(priorities) < 6 or 1 not in priorities:
            fail("V2", f"incidents: priorities {sorted(priorities)}; need at least 6 distinct, including 1")
    if case.signature:
        if case.scenario == 2 and sum(p for _, _, p in alarms) < 6 * n:
            fail("V7", "Mountain Earthquake: mean alarm priority is below 6.0")
        if case.scenario == 4 and case.tier in ("M", "L") and 2 * n < 3 * ticks:
            fail("V7", f"Urban Flash Flood: {n / ticks:.2f} alarms per tick, needs at least 1.5")
