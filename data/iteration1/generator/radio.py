"""Radio module: the radio log, the six search patterns with their counts and
the two garbled reports. Also builds the near-miss trap (case 49)."""

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
PATTERN_LENGTHS = (2, 4, 8, 12, 20, 40)
CELL_LIMIT = 10_000

CALLS = ["HQ", "UNIT", "TRUCK", "BOAT", "MEDIC", "TEAM", "CAMP", "POST"]
NEEDS = ["WATER", "FOOD", "MEDICINE", "TOOLS", "BLANKETS", "FUEL", "RESCUE", "DOCTOR"]
STATUS = ["ROAD-BLOCKED", "ROAD-CLEAR", "BRIDGE-DOWN", "WATER-RISING",
          "ALL-SAFE", "INJURED", "TRAPPED", "EVACUATING"]


def generate(case):
    rng = case.rng("radio")
    n = case.size("log", rng)
    if case.case_no == 49:
        log, patterns = near_miss_trap(rng, n)
    else:
        log = build_log(case, rng, n)
        patterns = pick_patterns(rng, log)

    report_a, report_b, edits = make_reports(case, rng)
    parts = [log[i:i + CELL_LIMIT] for i in range(0, len(log), CELL_LIMIT)]
    return {
        "sheets": {
            "radio_log": [(p + 1, text) for p, text in enumerate(parts)],
            "radio_patterns": [(i, pat, count_occurrences(log, pat))
                               for i, pat in enumerate(patterns)],
            "radio_reports": [(report_a, report_b)],
        },
        # edit_bound: the number of edits applied, never less than the true minimum
        "fields": {"edit_bound": edits},
    }


def message(rng):
    """One radio message, e.g. UNIT12_NEED_WATER_AT_S48_OVER."""
    words = [f"{rng.choice(CALLS)}{rng.randint(1, 99)}"]
    if rng.random() < 0.5:
        words += ["NEED", rng.choice(NEEDS)]
    else:
        words.append(rng.choice(STATUS))
    words += ["AT", f"{rng.choice('SHJ')}{rng.randint(0, 999)}", rng.choice(["OVER", "OUT", "COPY"])]
    return "_".join(words) + "_"


def build_log(case, rng, n):
    noisy = case.signature and case.scenario == 3   # Coastal Cyclone: the radio is full of noise
    beacon = case.signature and case.scenario == 6  # Outbreak Camp: beacons repeat the same messages
    for _ in range(100):
        pieces, length = [], 0
        while length < n:
            piece = "SOS_" * rng.randint(3, 12) if beacon and rng.random() < 0.6 else message(rng)
            pieces.append(piece)
            length += len(piece)
        log = list("".join(pieces)[:n])
        noise = 0.15 if noisy else 0.02
        for i in range(n):
            if rng.random() < noise:
                log[i] = rng.choice(ALPHABET)
        if noisy:
            # A static burst that contains every symbol once.
            burst = rng.sample(ALPHABET, len(ALPHABET))
            start = rng.randint(0, n - len(burst))
            log[start:start + len(burst)] = burst
        log = "".join(log)
        if not beacon or 4 * max(log.count(s) for s in ALPHABET) >= n:
            return log
    raise RuntimeError(f"{case.case_id}: beacon symbol below 25%")


def pick_patterns(rng, log):
    """Lengths 2, 4, 8 and 12 are cut from the log, so they occur. Lengths 20
    and 40 are cut from the log with one symbol changed (near misses); at
    least one pattern must not occur, so we redraw until one does not."""
    for _ in range(100):
        patterns = []
        for length in PATTERN_LENGTHS:
            start = rng.randint(0, len(log) - length)
            pattern = log[start:start + length]
            if length >= 20:
                i = rng.randrange(length)
                pattern = pattern[:i] + rng.choice(ALPHABET.replace(pattern[i], "")) + pattern[i + 1:]
            patterns.append(pattern)
        counts = [count_occurrences(log, p) for p in patterns]
        if sum(c > 0 for c in counts) >= 2 and 0 in counts:
            return patterns
    raise RuntimeError("no pattern set with a missing pattern")


def near_miss_trap(rng, n):
    """Case 49: a jammed carrier repeats the one-symbol block B for at least
    94% of the log, broken by a few short messages. Each pattern is
    B * (length - 1) followed by another symbol, so its first length - 1
    symbols match almost everywhere and the last one almost never does."""
    block = rng.choice(ALPHABET[:26])
    noise_total = round(n * rng.uniform(0.03, 0.06))
    segments = []
    while sum(len(s) for s in segments) < noise_total:
        segments.append(message(rng).replace(block, rng.choice(ALPHABET.replace(block, ""))))
    breakers = sorted({s[0] for s in segments})
    # The longest pattern ends with a symbol that never follows a run of B,
    # so it does not occur; the others end with symbols that do.
    unused = [s for s in ALPHABET if s != block and s not in breakers]
    endings = [rng.choice(breakers) for _ in PATTERN_LENGTHS[:-1]] + [rng.choice(unused)]
    patterns = [block * (length - 1) + end for length, end in zip(PATTERN_LENGTHS, endings)]

    runs_total = n - sum(len(s) for s in segments)
    cuts = sorted(rng.sample(range(1, runs_total // 100), len(segments)))
    runs = [100 * (b - a) for a, b in zip([0] + cuts, cuts)]
    runs.append(runs_total - sum(runs))
    log = "".join(block * r + s for r, s in zip(runs, segments)) + block * runs[-1]
    return log, patterns


def make_reports(case, rng):
    """report_b is report_a after a few random insertions, deletions and
    replacements; the number of edits is an upper bound on the edit distance."""
    lo, hi = case.size_range("report")
    while True:
        length = rng.randint(lo, hi)
        text = ""
        while len(text) < length:
            text += message(rng)
        a = text[:length]
        b = list(a)
        edits = rng.randint(1, max(1, length // 5))
        for _ in range(edits):
            op = rng.choice(("insert", "delete", "replace"))
            if op == "insert" or not b:
                b.insert(rng.randint(0, len(b)), rng.choice(ALPHABET))
            elif op == "delete":
                del b[rng.randrange(len(b))]
            else:
                i = rng.randrange(len(b))
                b[i] = rng.choice(ALPHABET.replace(b[i], ""))
        b = "".join(b)
        if lo <= len(b) <= hi:
            return a, b, edits


def count_occurrences(text, pattern):
    """Occurrences of pattern in text, overlaps included."""
    count, i = 0, text.find(pattern)
    while i != -1:
        count += 1
        i = text.find(pattern, i + 1)
    return count
