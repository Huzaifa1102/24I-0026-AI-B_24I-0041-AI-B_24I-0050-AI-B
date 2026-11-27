"""Larger instances for the experiments (Section 4.3).

A pool joins the same data of consecutive master cases and renumbers the
ids from 1. Networks are never pooled (a disjoint union is not connected):
larger maps are synthetic connected graphs built from the group seed.
"""

import random


def pool_crates(cases):
    """Crates appended: (crate_id, weight, value) with ids 1, 2, ..."""
    pooled = []
    for case in cases:
        for row in case.table("crates"):
            pooled.append((len(pooled) + 1, row[2], row[3]))
    return pooled


def pool_windows(cases):
    """Windows of the i-th case shifted by 1440 * i minutes:
    (window_id, start, finish, value)."""
    pooled = []
    for i, case in enumerate(cases):
        for _, start, finish, value in case.table("windows"):
            pooled.append((len(pooled) + 1, start + 1440 * i, finish + 1440 * i, value))
    return pooled


def pool_alarms(cases):
    """Alarm ticks shifted past the last tick of the previous case:
    (alarm_id, tick, priority) in arrival order."""
    pooled, offset = [], 0
    for case in cases:
        alarms = case.table("incidents")
        for _, tick, priority in alarms:
            pooled.append((len(pooled) + 1, tick + offset, priority))
        if alarms:
            offset = pooled[-1][1] + 1
    return pooled


def synthetic_graph(V, extra_per_location=1.0, seed=21):
    """A connected map of V locations: a random spanning tree (location i
    joins a random earlier one) plus about extra_per_location * V extra
    roads, minutes uniform from 1 to 60, penalties from {0, 1, 2, 4, 6}
    (0 at the HQ). Returns (locations, roads) in the master format."""
    rng = random.Random(f"{seed}-synthetic-{V}-{extra_per_location}")
    pairs = set()
    for v in range(1, V):
        pairs.add((rng.randrange(v), v))
    target = (V - 1) + int(extra_per_location * V)
    limit = V * (V - 1) // 2
    while len(pairs) < min(target, limit):
        u, v = rng.randrange(V), rng.randrange(V)
        if u != v:
            pairs.add((min(u, v), max(u, v)))
    locations = [(0, "D", 0)] + [(i, "J", rng.choice((0, 1, 2, 4, 6))) for i in range(1, V)]
    roads = [(no, u, v, rng.randint(1, 60), rng.randint(1, 100)) for no, (u, v) in enumerate(sorted(pairs))]
    return locations, roads
