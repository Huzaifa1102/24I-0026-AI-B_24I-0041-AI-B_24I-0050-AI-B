"""Merge sort written from scratch, used wherever a module needs an order.

compare(a, b) is negative when a must come before b. The sort is stable and
bottom-up (no recursion). ops counts key comparisons and element moves, the
measures of the "Ordering" family.
"""

from collections import Counter


def merge_sort(items, compare, ops=None):
    ops = ops if ops is not None else Counter()
    src = list(items)
    n = len(src)
    width = 1
    while width < n:
        dst = []
        for lo in range(0, n, 2 * width):
            mid, hi = min(lo + width, n), min(lo + 2 * width, n)
            i, j = lo, mid
            while i < mid and j < hi:
                ops["comparisons"] += 1
                if compare(src[j], src[i]) < 0:
                    dst.append(src[j])
                    j += 1
                else:
                    dst.append(src[i])
                    i += 1
            dst.extend(src[i:mid])
            dst.extend(src[j:hi])
        ops["moves"] += n
        src = dst
        width *= 2
    return src
