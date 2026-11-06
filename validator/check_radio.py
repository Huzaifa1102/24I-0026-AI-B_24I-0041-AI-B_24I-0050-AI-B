"""Radio checks: log parts (V2, V5), pattern counts and edit_bound (V5), the
radio signature rules (V7) and the near-miss trap 49 (V8)."""

from collections import Counter

import spec


def check(case, fail):
    parts = case.sheets["radio_log"]
    if [p[0] for p in parts] != list(range(1, len(parts) + 1)):
        fail("V5", "radio_log: parts must run 1, 2, ... in order")
    for part, text in parts:
        if len(text) > 10_000:
            fail("V5", f"radio_log: part {part} holds {len(text)} symbols, at most 10,000")
    log = "".join(text for _, text in parts)
    lo, hi = spec.size_range(case.no, "log")
    if not lo <= len(log) <= hi:
        fail("V2", f"radio_log: {len(log)} symbols, allowed {lo} to {hi}")
    if set(log) - spec.ALPHABET:
        fail("V2", f"radio_log: symbols {sorted(set(log) - spec.ALPHABET)} are not in the 38-symbol alphabet")

    patterns = case.sheets["radio_patterns"]
    if [p[0] for p in patterns] != list(range(6)):
        fail("V3", "radio_patterns: pattern_no must be 0 to 5, exactly six patterns")
    if [len(p[1]) for p in patterns] != spec.PATTERN_LENGTHS:
        fail("V2", f"radio_patterns: lengths {[len(p[1]) for p in patterns]}, expected {spec.PATTERN_LENGTHS}")
    occurring = 0
    for no, pattern, count in patterns:
        if set(pattern) - spec.ALPHABET:
            fail("V2", f"radio_patterns: pattern {no} uses symbols outside the alphabet")
        true_count = occurrences(log, pattern)
        occurring += true_count > 0
        if count != true_count:
            fail("V5", f"radio_patterns: pattern {no} has count {count}, but it occurs {true_count} times")
    if occurring < 2 or occurring == len(patterns):
        fail("V5", f"radio_patterns: {occurring} of the patterns occur; at least two must occur and one must not")

    reports = case.sheets["radio_reports"]
    if len(reports) != 1:
        fail("V3", f"radio_reports: {len(reports)} rows, expected 1")
    else:
        a, b = reports[0]
        lo, hi = spec.size_range(case.no, "report")
        if not (lo <= len(a) <= hi and lo <= len(b) <= hi):
            fail("V2", f"radio_reports: lengths {len(a)} and {len(b)}, allowed {lo} to {hi}")
        if set(a + b) - spec.ALPHABET:
            fail("V2", "radio_reports: a report uses symbols outside the alphabet")
        bound, distance = case.row["edit_bound"], edit_distance(a, b)
        if not distance <= bound <= len(a) + len(b):
            fail("V5", f"cases: edit_bound {bound}, but the edit distance is {distance} "
                       f"(allowed {distance} to {len(a) + len(b)})")

    if case.signature:
        if case.scenario == 3 and len(set(log)) < 30:
            fail("V7", f"Coastal Cyclone: the log uses {len(set(log))} of the 38 symbols, needs 30")
        if case.scenario == 6 and log and 4 * Counter(log).most_common(1)[0][1] < len(log):
            fail("V7", "Outbreak Camp: no symbol is at least 25% of the log")
    if case.no == 49:
        trap_49(fail, log, patterns)


def occurrences(text, pattern):
    """Start positions where pattern matches, overlaps included."""
    m = len(pattern)
    return sum(1 for i in range(len(text) - m + 1) if text[i:i + m] == pattern)


def edit_distance(a, b):
    """Fewest insertions, deletions and replacements, two rows of the DP table."""
    previous = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        current = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            current[j] = min(previous[j] + 1, current[j - 1] + 1,
                             previous[j - 1] + (a[i - 1] != b[j - 1]))
        previous = current
    return previous[-1]


def trap_49(fail, log, patterns):
    """At least 90% of the log is repetitions of one block of at most 8
    symbols; for at least four patterns the first (length - 1) symbols match
    at no fewer than half of all start positions."""
    covered = max(block_coverage(log, size) for size in range(1, 9))
    if 10 * covered < 9 * len(log):
        fail("V8", f"trap 49: the best block of at most 8 symbols covers {covered} of {len(log)} symbols, needs 90%")
    near = 0
    for _, pattern, _ in patterns:
        m = len(pattern)
        starts = len(log) - m + 1
        prefix = pattern[:-1]
        hits = sum(1 for i in range(starts) if log[i:i + m - 1] == prefix)
        near += 2 * hits >= starts
    if near < 4:
        fail("V8", f"trap 49: only {near} patterns have their first length - 1 symbols matching at half the positions")


def block_coverage(log, size):
    """Symbols covered by back-to-back copies of the most common block of this size."""
    block = Counter(log[i:i + size] for i in range(len(log) - size + 1)).most_common(1)[0][0]
    covered = i = 0
    while i < len(log):
        if log.startswith(block, i):
            covered += size
            i += size
        else:
            i += 1
    return covered
