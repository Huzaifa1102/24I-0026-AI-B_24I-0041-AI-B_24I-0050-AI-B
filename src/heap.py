"""Binary min-heap written from scratch: Module D's queue and the priority
queue of Dijkstra in Module B.

Entries are (key, item) pairs and only keys are compared, with <. ops counts
key comparisons and element moves (a swap counts as 2), the measures of the
"Queues" family.
"""

from collections import Counter


class BinaryHeap:
    def __init__(self, ops=None):
        self._a = []
        self.ops = ops if ops is not None else Counter()

    def __len__(self):
        return len(self._a)

    def push(self, key, item):
        a, ops = self._a, self.ops
        a.append((key, item))
        ops["moves"] += 1
        i = len(a) - 1
        while i > 0:
            parent = (i - 1) // 2
            ops["comparisons"] += 1
            if not a[i][0] < a[parent][0]:
                break
            a[i], a[parent] = a[parent], a[i]
            ops["moves"] += 2
            i = parent

    def pop(self):
        """Removes and returns the (key, item) with the smallest key."""
        a, ops = self._a, self.ops
        if not a:
            raise IndexError("pop from an empty heap")
        top = a[0]
        last = a.pop()
        ops["moves"] += 1
        if a:
            a[0] = last
            ops["moves"] += 1
            i, n = 0, len(a)
            while True:
                child = 2 * i + 1
                if child >= n:
                    break
                if child + 1 < n:
                    ops["comparisons"] += 1
                    if a[child + 1][0] < a[child][0]:
                        child += 1
                ops["comparisons"] += 1
                if not a[child][0] < a[i][0]:
                    break
                a[i], a[child] = a[child], a[i]
                ops["moves"] += 2
                i = child
        return top

    def peek(self):
        if not self._a:
            raise IndexError("peek at an empty heap")
        return self._a[0]
