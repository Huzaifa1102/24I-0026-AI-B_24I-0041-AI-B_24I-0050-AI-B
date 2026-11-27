"""Module D and heap tests: the heap order, a brute-force release order as
reference, ties, idle ticks, and master cases (heap = sorted-list baseline)."""

import os
import random
import unittest

from src import emergency, loader
from src.heap import BinaryHeap

HAVE_DATA = os.path.exists(os.path.join(loader.DEFAULT_DIR, "cases.csv"))


def brute_force(alarms):
    """Reference: at every tick scan all waiting alarms for the most urgent."""
    waiting, order, i, t = [], [], 0, 0
    while i < len(alarms) or waiting:
        if not waiting and alarms[i][1] > t:
            t = alarms[i][1]
        while i < len(alarms) and alarms[i][1] <= t:
            waiting.append(alarms[i])
            i += 1
        best = waiting[0]
        for a in waiting:
            if emergency.urgency(a) < emergency.urgency(best):
                best = a
        waiting.remove(best)
        order.append((t, best[0]))
        t += 1
    return order


def random_alarms(rng, n, rate):
    ticks = sorted(rng.randint(0, max(0, int(n / rate))) for _ in range(n))
    return [(i + 1, t, rng.randint(1, 10)) for i, t in enumerate(ticks)]


class Heap(unittest.TestCase):
    def test_pops_in_key_order(self):
        rng = random.Random(21)
        for _ in range(100):
            keys = [rng.randint(0, 50) for _ in range(rng.randint(0, 60))]
            h = BinaryHeap()
            for k in keys:
                h.push(k, k)
            self.assertEqual([h.pop()[0] for _ in keys], sorted(keys))
            self.assertEqual(len(h), 0)

    def test_empty_heap_raises(self):
        with self.assertRaises(IndexError):
            BinaryHeap().pop()


class HandMade(unittest.TestCase):
    def test_urgency_order_and_ties(self):
        # priority 9 first; equal priority: earlier tick, then lower alarm_id
        alarms = [(1, 0, 4), (2, 0, 9), (3, 1, 9), (4, 1, 4), (5, 1, 4)]
        self.assertEqual(emergency.release_heap(alarms), [(0, 2), (1, 3), (2, 1), (3, 4), (4, 5)])

    def test_alarm_not_present_yet_is_not_released(self):
        self.assertEqual(emergency.release_heap([(1, 0, 1), (2, 1, 10)]), [(0, 1), (1, 2)])

    def test_idle_ticks_are_skipped(self):
        self.assertEqual(emergency.release_heap([(1, 0, 5), (2, 9, 5)]), [(0, 1), (9, 2)])

    def test_empty_stream(self):
        self.assertEqual(emergency.release_heap([]), [])
        self.assertEqual(emergency.release_sorted_list([]), [])


class AgainstBruteForce(unittest.TestCase):
    def test_random_streams(self):
        rng = random.Random(21)
        for _ in range(150):
            alarms = random_alarms(rng, rng.randint(1, 80), rng.choice((0.5, 1.0, 1.5, 3.0)))
            expected = brute_force(alarms)
            self.assertEqual(emergency.release_heap(alarms), expected)
            self.assertEqual(emergency.release_sorted_list(alarms), expected)


@unittest.skipUnless(HAVE_DATA, "master dataset not in data/master")
class MasterData(unittest.TestCase):
    def test_sample_and_trap_cases(self):
        index = loader.case_index()
        ids = loader.sample(index, "M", 20) + loader.sample(index, "X", 4)
        for case in loader.load_cases(ids, ["incidents"], index=index).values():
            alarms = case.table("incidents")
            order = emergency.release_heap(alarms)
            self.assertEqual(order, emergency.release_sorted_list(alarms), case.id)
            self.assertEqual(sorted(a for _, a in order), [a[0] for a in alarms])
            ticks = [t for t, _ in order]
            self.assertTrue(all(p < q for p, q in zip(ticks, ticks[1:])), case.id)


if __name__ == "__main__":
    unittest.main()
