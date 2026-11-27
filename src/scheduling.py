"""Module C, rescue scheduling: which windows to staff.

Windows are (window_id, start, finish, value). Two windows are compatible
when they do not overlap; touching windows (one finishes when the other
starts) are compatible. Every function returns the chosen window_ids.
"""

from collections import Counter

from .sorting import merge_sort


def by_finish(a, b):
    """Finish ascending, ties by window_id."""
    return (a[2] - b[2]) or (a[0] - b[0])


def most_windows(windows, ops=None):
    """Most windows: earliest finish first, take every window that starts at
    or after the last chosen finish. O(n log n). Optimal by the exchange
    argument: the earliest-finishing window leaves the most room."""
    ops = ops if ops is not None else Counter()
    chosen, last = [], None
    for wid, start, finish, _ in merge_sort(windows, by_finish, ops):
        ops["items"] += 1
        if last is None or start >= last:
            chosen.append(wid)
            last = finish
    return chosen


def last_compatible(finishes, start, ops):
    """Binary search: how many windows (in finish order) finish at or before
    start, i.e. the index just past the last compatible one."""
    lo, hi = 0, len(finishes)
    while lo < hi:
        mid = (lo + hi) // 2
        ops["comparisons"] += 1
        if finishes[mid] <= start:
            lo = mid + 1
        else:
            hi = mid
    return lo


def best_value(windows, ops=None):
    """Most total value: weighted interval scheduling, O(n log n).
    best[j] is the best value using the first j windows in finish order:
    either skip window j, or take it plus best[p(j)], where p(j) counts the
    windows that finish by its start. Returns (value, chosen window_ids)."""
    ops = ops if ops is not None else Counter()
    ws = merge_sort(windows, by_finish, ops)
    finishes = [w[2] for w in ws]
    best = [0] * (len(ws) + 1)
    prev = [0] * (len(ws) + 1)
    for j, (_, start, _, value) in enumerate(ws, start=1):
        prev[j] = last_compatible(finishes, start, ops)
        best[j] = max(best[j - 1], best[prev[j]] + value)
        ops["cells"] += 1
    chosen, j = [], len(ws)
    while j > 0:
        if best[j] != best[j - 1]:
            chosen.append(ws[j - 1][0])
            j = prev[j]
        else:
            j -= 1
    chosen.reverse()
    return best[-1], chosen


def by_value(a, b):
    """Value descending, ties by window_id."""
    return (b[3] - a[3]) or (a[0] - b[0])


def value_first(windows, ops=None):
    """Baseline: highest value first, keeping each window that is compatible
    with all windows already kept. O(n^2) checks in the worst case."""
    ops = ops if ops is not None else Counter()
    kept = []
    for window in merge_sort(windows, by_value, ops):
        ops["items"] += 1
        ok = True
        for other in kept:
            ops["checks"] += 1
            if window[1] < other[2] and other[1] < window[2]:
                ok = False
                break
        if ok:
            kept.append(window)
    return sum(w[3] for w in kept), [w[0] for w in kept]
