"""Experiment harness (Section 7.3): time, memory, operation counts, the
results file and growth fits.

Time: one discarded warm-up run, then the median of 5 runs and the
interquartile range, with time.perf_counter, single-threaded, data loading
excluded. Memory: the peak of new allocations during one extra run
(tracemalloc), i.e. memory beyond the input that already exists. A warm-up
run longer than 5 minutes is recorded as DNF and the size is not repeated.
"""

import csv
import math
import os
import time
import tracemalloc
from collections import Counter

COLUMNS = ["module", "experiment", "algorithm", "instance", "size", "size2",
           "time_s", "time_iqr_s", "ops", "mem_bytes", "status", "note"]
DNF_SECONDS = 300


def quartiles(values):
    """(q1, median, q3) with linear interpolation between ranks."""
    xs = sorted(values)

    def at(q):
        pos = q * (len(xs) - 1)
        lo = math.floor(pos)
        hi = min(lo + 1, len(xs) - 1)
        return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)

    return at(0.25), at(0.5), at(0.75)


def measure(run, runs=5, ops_key=None):
    """run(ops) runs the algorithm once on prepared input and fills the
    Counter ops. Returns the measured columns of one results row; ops is
    ops[ops_key], or the sum of all counts when ops_key is None."""
    ops = Counter()
    try:
        start = time.perf_counter()
        run(ops)
        warm = time.perf_counter() - start
    except Exception as exc:
        return {"time_s": "", "time_iqr_s": "", "ops": "", "mem_bytes": "", "status": "FAIL",
                "note": f"{type(exc).__name__}: {exc}"}
    count = ops[ops_key] if ops_key else sum(ops.values())
    if warm > DNF_SECONDS:
        return {"time_s": round(warm, 6), "time_iqr_s": "", "ops": count, "mem_bytes": "", "status": "DNF",
                "note": f"warm-up took {warm:.0f} s, over the {DNF_SECONDS} s limit"}
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        run(Counter())
        times.append(time.perf_counter() - start)
    tracemalloc.start()
    run(Counter())
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    q1, median, q3 = quartiles(times)
    return {"time_s": round(median, 6), "time_iqr_s": round(q3 - q1, 6), "ops": count,
            "mem_bytes": peak, "status": "OK", "note": ""}


def write_results(path, rows):
    """Appends rows (dicts with the COLUMNS) to a CSV, writing the header
    when the file is new."""
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new:
            writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in COLUMNS})


def _line_fit(xs, ys):
    """Least squares y = a + b x with the 95% confidence interval of b and R^2."""
    from scipy import stats  # analysis only, never inside an algorithm
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    a = my - b * mx
    residual = sum((y - a - b * x) ** 2 for x, y in zip(xs, ys))
    total = sum((y - my) ** 2 for y in ys)
    r2 = 1 - residual / total if total else 1.0
    se = math.sqrt(residual / (n - 2) / sxx) if n > 2 else float("nan")
    half = stats.t.ppf(0.975, n - 2) * se if n > 2 else float("nan")
    return a, b, (b - half, b + half), r2


def fit_power(sizes, values):
    """Log-log fit value = c * size^k (polynomial growth). Returns the slope k,
    its 95% CI, R^2 and the relative error of the fit at every size."""
    a, k, ci, r2 = _line_fit([math.log(s) for s in sizes], [math.log(v) for v in values])
    predicted = [math.exp(a) * s ** k for s in sizes]
    return {"slope": k, "ci95": ci, "r2": r2, "coef": math.exp(a), "predicted": predicted,
            "rel_error": [(p - v) / v for p, v in zip(predicted, values)]}


def fit_exponential(sizes, values):
    """Semi-log fit value = c * base^size (exponential growth). Returns the
    base, the 95% CI of the base, R^2 and the relative errors."""
    a, b, ci, r2 = _line_fit(list(sizes), [math.log(v) for v in values])
    predicted = [math.exp(a + b * s) for s in sizes]
    return {"base": math.exp(b), "ci95": (math.exp(ci[0]), math.exp(ci[1])), "r2": r2, "predicted": predicted,
            "rel_error": [(p - v) / v for p, v in zip(predicted, values)]}
