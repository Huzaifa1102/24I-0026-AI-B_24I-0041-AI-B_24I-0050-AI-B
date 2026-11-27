"""Experiments for Module B (Section 7.3).

    python -m src.exp_b [--out results/results_B.csv] [--quick]

B1: Dijkstra (primary) against BFS fewest-roads (baseline) on seeded
synthetic connected maps with V = 1,000 to 16,000 locations and about 2V
roads (networks are never pooled). B2: the same on the first five cases of
our tier-L sample. The cost of each route to the last location is in note.
"""

import argparse
import os

from . import bench, loader, pooling, routing

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "results_B.csv")


def measure_map(experiment, instance, locations, roads, target):
    penalties = [p for _, _, p in locations]
    adj = routing.build_adjacency(len(locations), roads)
    cost, _ = routing.cheapest_costs(adj, penalties, 0)
    fewest = routing.route_to(routing.fewest_roads(adj, 0), target)
    fewest_cost = routing.route_cost(fewest, adj, penalties)
    rows = []
    for name, run, ops_key in (
        ("Dijkstra (binary heap)", lambda ops: routing.cheapest_costs(adj, penalties, 0, ops), "relaxations"),
        ("BFS fewest roads (baseline)", lambda ops: routing.fewest_roads(adj, 0, ops), "edges_examined"),
    ):
        row = bench.measure(run, ops_key=ops_key)
        row.update(module="B", experiment=experiment, algorithm=name, instance=instance,
                   size=len(locations), size2=len(roads),
                   note=f"route cost to {target}: cheapest {cost[target]}, fewest roads {fewest_cost}; ops={ops_key}")
        rows.append(row)
        print(f"  {name:28} V={len(locations):6} E={len(roads):6} median {row['time_s']} s  {row['status']}")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=OUT)
    parser.add_argument("--quick", action="store_true", help="tiny sizes, only to check the script runs")
    args = parser.parse_args(argv)
    sizes = [50, 100, 200, 400, 800] if args.quick else [1000, 2000, 4000, 8000, 16000]
    rows = []
    print("B1: synthetic connected maps")
    for V in sizes:
        locations, roads = pooling.synthetic_graph(V, 1.0)
        rows += measure_map("B1 synthetic maps", f"synthetic V={V} seed 21", locations, roads, V - 1)
    print("B2: our tier-L sample")
    index = loader.case_index()
    ids = loader.sample(index, "L", 2 if args.quick else 5)
    cases = loader.load_cases(ids, ["locations", "roads"], index=index)
    for case_id in ids:
        case = cases[case_id]
        rows += measure_map("B2 tier-L sample", case_id, case.table("locations"), case.table("roads"),
                            case.info["target_0"])
    bench.write_results(args.out, rows)
    print(f"wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
