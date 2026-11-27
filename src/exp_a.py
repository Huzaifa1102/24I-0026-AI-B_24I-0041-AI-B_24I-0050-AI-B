"""Experiments for Module A (Section 7.3).

    python -m src.exp_a [--out results/results_A.csv] [--quick]

A1: DP knapsack (primary) against the ratio greedy (baseline) on the first
n crates of the pool of our tier-M sample (Section 4.3), n = 125 to 2,000,
with the capacity W fixed at 30% of the pooled weight, so W grows with n.
The value each algorithm reaches is in note.
"""

import argparse
import os

from . import bench, inventory, loader, pooling

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "results_A.csv")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=OUT)
    parser.add_argument("--quick", action="store_true", help="tiny sizes, only to check the script runs")
    args = parser.parse_args(argv)
    sizes = [10, 20, 40, 80, 160] if args.quick else [125, 250, 500, 1000, 2000]
    index = loader.case_index()
    ids = loader.sample(index, "M")
    pool = pooling.pool_crates(loader.load_cases(ids, ["crates"], index=index)[i] for i in ids)
    rows = []
    for n in sizes:
        crates = pool[:n]
        capacity = 3 * sum(c[1] for c in crates) // 10
        best = inventory.best_load(crates, capacity)[0]
        greedy = inventory.ratio_greedy(crates, capacity)[0]
        for name, run, ops_key in (
            ("DP knapsack", lambda ops: inventory.best_load(crates, capacity, ops), "cells"),
            ("ratio greedy (baseline)", lambda ops: inventory.ratio_greedy(crates, capacity, ops), "comparisons"),
        ):
            row = bench.measure(run, ops_key=ops_key)
            row.update(module="A", experiment="A1 pooled crates", algorithm=name,
                       instance=f"first {n} crates of the tier-M sample pool", size=n, size2=capacity,
                       note=f"value: DP {best}, greedy {greedy} ({100 * greedy / best:.2f}%); ops={ops_key}")
            rows.append(row)
            print(f"  {name:24} n={n:5} W={capacity:6} median {row['time_s']} s  {row['status']}")
    bench.write_results(args.out, rows)
    print(f"wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
