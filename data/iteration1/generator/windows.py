"""Windows module: rescue windows (start, finish, value) in the minutes of one
day. On tier S also the exhaustive-search claims window_count_opt and
window_value_opt (touching windows are compatible)."""

from bisect import bisect_left, bisect_right

DAY = 1440


def generate(case):
    rng = case.rng("windows")
    n = case.size("windows", rng)
    cyclone = case.signature and case.scenario == 3
    for _ in range(500):
        windows = bursts(rng, n) if cyclone else spread(rng, n)
        add_touching_pairs(rng, windows)
        # Coastal Cyclone: every window overlaps at least 2 others on average.
        if not cyclone or total_overlaps(windows) >= 2 * n:
            break
    else:
        raise RuntimeError(f"{case.case_id}: windows do not overlap enough")

    rows = [(i + 1, s, f, v) for i, (s, f, v) in enumerate(windows)]
    result = {"sheets": {"windows": rows}}
    if case.tier == "S":
        count, value = exhaustive(rows)
        result["claims"] = {"window_count_opt": count, "window_value_opt": value}
    return result


def spread(rng, n):
    """Windows of 20 minutes to 4 hours anywhere in the day."""
    windows = []
    for _ in range(n):
        duration = rng.randint(20, 240)
        start = rng.randint(0, DAY - duration)
        windows.append([start, start + duration, rng.randint(1, 100)])
    return windows


def bursts(rng, n):
    """Storm surge: short windows (5 to 60 minutes) packed around a few
    moments of the day, so they overlap."""
    centres = [rng.randint(60, DAY - 60) for _ in range(max(1, n // 6))]
    windows = []
    for _ in range(n):
        duration = rng.randint(5, 60)
        start = min(DAY - duration, max(0, rng.choice(centres) + rng.randint(-40, 40)))
        windows.append([start, start + duration, rng.randint(1, 100)])
    return windows


def add_touching_pairs(rng, windows):
    """Make two disjoint pairs touch: window b starts when window a finishes."""
    a1, b1, a2, b2 = rng.sample(range(len(windows)), 4)
    for a, b in ((a1, b1), (a2, b2)):
        if windows[a][1] > DAY - 5:  # no room after a: move a earlier
            duration = windows[a][1] - windows[a][0]
            windows[a][0] = rng.randint(0, DAY - 5 - duration)
            windows[a][1] = windows[a][0] + duration
        duration = min(windows[b][1] - windows[b][0], DAY - windows[a][1])
        windows[b][0] = windows[a][1]
        windows[b][1] = windows[b][0] + duration


def total_overlaps(windows):
    """Sum over all windows of the number of other windows it overlaps
    (touching is not overlapping). Window j overlaps i when s_j < f_i and
    f_j > s_i; the windows with f_j <= s_i are a subset of those with
    s_j < f_i, so the count is a difference of two binary searches."""
    starts = sorted(w[0] for w in windows)
    finishes = sorted(w[1] for w in windows)
    return sum(bisect_left(starts, f) - bisect_right(finishes, s) - 1 for s, f, _ in windows)


def exhaustive(rows):
    """Visit every set of pairwise compatible windows: in start order each
    chosen window must start at or after the finish of the previous one."""
    ws = sorted(rows, key=lambda w: w[1])
    best_count = best_value = 0

    def extend(last_finish, i, count, value):
        nonlocal best_count, best_value
        best_count = max(best_count, count)
        best_value = max(best_value, value)
        for j in range(i, len(ws)):
            if ws[j][1] >= last_finish:
                extend(ws[j][2], j + 1, count + 1, value + ws[j][3])

    extend(0, 0, 0, 0)
    return best_count, best_value
