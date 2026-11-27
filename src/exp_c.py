"""Experiments for Module C (Section 7.3).

    python -m src.exp_c [--out results/results_C.csv] [--quick]

C1: earliest finish (most windows) and the weighted interval DP (most value,
primary) against value first (baseline) on the first n windows of the pool
of our tier-M sample (each case shifted by one day, Section 4.3),
n = 500 to 8,000. The count and value reached are in note.
"""

import argparse
import os

from . import bench, loader, pooling, scheduling

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "results_C.csv")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=OUT)
    parser.add_argument("--quick", action="store_true", help="tiny sizes, only to check the script runs")
    args = parser.parse_args(argv)
    sizes = [20, 40, 80, 160, 320] if args.quick else [500, 1000, 2000, 4000, 8000]
    index = loader.case_index()
    ids = loader.sample(index, "M")
    pool = pooling.pool_windows(loader.load_cases(ids, ["windows"], index=index)[i] for i in ids)
    rows = []
    for n in sizes:
        windows = pool[:n]
        count = len(scheduling.most_windows(windows))
        best = scheduling.best_value(windows)[0]
        baseline = scheduling.value_first(windows)[0]
        note = f"most windows {count}; value: DP {best}, value first {baseline} ({100 * baseline / best:.2f}%)"
        for name, run, ops_key in (
            ("earliest finish (count)", lambda ops: scheduling.most_windows(windows, ops), "comparisons"),
            ("weighted interval DP", lambda ops: scheduling.best_value(windows, ops), "comparisons"),
            ("value first (baseline)", lambda ops: scheduling.value_first(windows, ops), "checks"),
        ):
            row = bench.measure(run, ops_key=ops_key)
            row.update(module="C", experiment="C1 pooled windows", algorithm=name,
                       instance=f"first {n} windows of the tier-M sample pool", size=n, size2="",
                       note=f"{note}; ops={ops_key}")
            rows.append(row)
            print(f"  {name:24} n={n:5} median {row['time_s']} s  {row['status']}")
    bench.write_results(args.out, rows)
    print(f"wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
