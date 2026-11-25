"""Module D, emergency queue: which alarm to answer first.

One alarm is released per tick: the most urgent of the alarms present
(arrived at that tick or earlier), where urgency is priority descending,
then tick ascending, then alarm_id ascending. Alarms are (alarm_id, tick,
priority) in arrival order; the result is a list of (release_tick, alarm_id).
When nobody is waiting, time jumps to the next arrival.
"""

from collections import Counter

from .heap import BinaryHeap


def urgency(alarm):
    """Smaller key = more urgent."""
    alarm_id, tick, priority = alarm
    return (-priority, tick, alarm_id)


def release_heap(alarms, ops=None):
    """Primary: a binary min-heap on the urgency key. O(m log m)."""
    ops = ops if ops is not None else Counter()
    heap = BinaryHeap(ops)
    order, i, n, t = [], 0, len(alarms), 0
    while i < n or len(heap):
        if not len(heap) and alarms[i][1] > t:
            t = alarms[i][1]
        while i < n and alarms[i][1] <= t:
            heap.push(urgency(alarms[i]), alarms[i][0])
            i += 1
        _, alarm_id = heap.pop()
        order.append((t, alarm_id))
        t += 1
    return order


def release_sorted_list(alarms, ops=None):
    """Baseline: a list kept sorted with the most urgent alarm at its end.
    An arrival is placed by scanning from the end (key comparisons), and the
    insertion shifts every alarm after it (counted as moves). O(m^2) when
    the queue grows."""
    ops = ops if ops is not None else Counter()
    waiting = []  # (key, alarm_id), least urgent first
    order, i, n, t = [], 0, len(alarms), 0
    while i < n or waiting:
        if not waiting and alarms[i][1] > t:
            t = alarms[i][1]
        while i < n and alarms[i][1] <= t:
            key = urgency(alarms[i])
            j = len(waiting)
            while j > 0:
                ops["comparisons"] += 1
                if not waiting[j - 1][0] < key:
                    break
                j -= 1
            waiting.insert(j, (key, alarms[i][0]))
            ops["moves"] += len(waiting) - j
            i += 1
        _, alarm_id = waiting.pop()
        ops["moves"] += 1
        order.append((t, alarm_id))
        t += 1
    return order
