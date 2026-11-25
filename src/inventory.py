"""Module A, relief inventory: which whole crates to load so that the total
weight is at most the capacity W and the total value is the largest
(the 0/1 knapsack problem).

Crates are (crate_id, weight, value), with the value of the day already
applied. Both functions return (total value, chosen crate_ids).
"""

from collections import Counter

from .sorting import merge_sort


def best_load(crates, capacity, ops=None):
    """Primary: dynamic programming over the capacity, O(nW) time.

    best[c] is the best value of the crates seen so far with weight at most
    c; it is updated from high to low c so each crate is used at most once.
    One bytearray row per crate records where the crate was taken, so the
    chosen crates can be read back from the end (O(nW) bytes of memory)."""
    ops = ops if ops is not None else Counter()
    best = [0] * (capacity + 1)
    took = []
    for _, weight, value in crates:
        ops["items"] += 1
        row = bytearray(capacity + 1)
        for c in range(capacity, weight - 1, -1):
            candidate = best[c - weight] + value
            if candidate > best[c]:
                best[c] = candidate
                row[c] = 1
        ops["cells"] += max(0, capacity - weight + 1)
        took.append(row)

    chosen, c = [], capacity
    for i in range(len(crates) - 1, -1, -1):
        if took[i][c]:
            chosen.append(crates[i][0])
            c -= crates[i][1]
    chosen.reverse()
    return best[capacity], chosen


def by_ratio(a, b):
    """Value per kg descending, compared exactly by cross-multiplication;
    ties by crate_id ascending."""
    left, right = a[2] * b[1], b[2] * a[1]
    if left != right:
        return -1 if left > right else 1
    return a[0] - b[0]


def ratio_greedy(crates, capacity, ops=None):
    """Baseline: take crates by value per kg and skip those that no longer
    fit. O(n log n), not always optimal (trap 47)."""
    ops = ops if ops is not None else Counter()
    weight = value = 0
    chosen = []
    for crate_id, w, v in merge_sort(crates, by_ratio, ops):
        ops["items"] += 1
        if weight + w <= capacity:
            weight += w
            value += v
            chosen.append(crate_id)
    return value, chosen
