"""Experiments for Module D (Section 7.3).

    python -m src.exp_d [--out results/results_D.csv] [--quick]

D1: the binary heap (primary) against the sorted list (baseline) on the
first m alarms of the pool of our tier-L sample (ticks continue after the
previous case, Section 4.3), m = 1,000 to 16,000. Arrivals of 1.2 to 1.8
per tick against one release per tick make the queue grow with m.
"""

import argparse
import os

from . import bench, emergency, loader, pooling

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "results_D.csv")


def longest_queue(alarms):
    """The largest number of alarms waiting at once (from the release order)."""
    order = emergency.release_heap(alarms)
    released, i, longest = 0, 0, 0
    for t, _ in order:
        while i < len(alarms) and alarms[i][1] <= t:
            i += 1
        longest = max(longest, i - released)
        released += 1
    return longest


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=OUT)
    parser.add_argument("--quick", action="store_true", help="tiny sizes, only to check the script runs")
    args = parser.parse_args(argv)
    sizes = [50, 100, 200, 400, 800] if args.quick else [1000, 2000, 4000, 8000, 16000]
    index = loader.case_index()
    ids = loader.sample(index, "L")
    pool = pooling.pool_alarms(loader.load_cases(ids, ["incidents"], index=index)[i] for i in ids)
    rows = []
    for m in sizes:
        alarms = pool[:m]
        note = f"longest queue {longest_queue(alarms)}"
        for name, run in (
            ("binary heap", lambda ops: emergency.release_heap(alarms, ops)),
            ("sorted list (baseline)", lambda ops: emergency.release_sorted_list(alarms, ops)),
        ):
            row = bench.measure(run, ops_key=None)
            row.update(module="D", experiment="D1 pooled alarms", algorithm=name,
                       instance=f"first {m} alarms of the tier-L sample pool", size=m, size2="",
                       note=f"{note}; ops=comparisons+moves")
            rows.append(row)
            print(f"  {name:22} m={m:6} median {row['time_s']} s  {row['status']}")
    bench.write_results(args.out, rows)
    print(f"wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
