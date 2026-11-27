# Prediction log

Every entry is written and committed **before** its experiment round is run
(the commit history shows the order). After the run, the "After the run"
part records what we got wrong and why. Times are on our test machine
(Intel 12-core laptop, Windows 11, Python 3.12), measured as described in
`src/bench.py`.

The only earlier runs of the experiment scripts were `--quick` smoke checks
on 2026-11-27 with tiny sizes (at most 800 elements), made only to confirm
that each script runs; they are not experiment rounds and are not in the
results.

---

## P-B1 and P-B2: Module B on synthetic maps and on our tier-L sample (Ahmed Raza)

- **Date and time:** 2026-11-27 22:57 (PKT), committed before the run.
- **Experiment:** `python -m src.exp_b`. B1: Dijkstra with our binary heap
  against BFS fewest roads on seeded synthetic connected maps, V = 1,000 to
  16,000 and E about 2V. B2: the same on the first five cases of our tier-L
  sample.
- **Expected winner:** BFS is faster (it never orders anything), but Dijkstra
  is the only one that gives the cheapest route; BFS is the baseline for
  route quality.
- **Numerical prediction:**
  - Log-log slope of Dijkstra's time: **1.10 +- 0.10**. BFS: **1.00 +- 0.10**.
  - Dijkstra at V = 16,000: about **0.15 s, within a factor of 2**; BFS 3 to 6
    times faster than Dijkstra at every size.
  - Route quality: on the synthetic maps the fewest-roads route to the last
    location costs **at least 1.2 times** the cheapest; on B2 at least 1.0.
- **Reasoning:** with E about 2V, Dijkstra does O(E) relaxations and at most
  O(E) heap operations of O(log V) each, so time grows like V log V; from
  V = 1,000 to 16,000, log V grows from about 10 to 14, which adds about 0.1
  to a slope of 1. BFS touches every road twice and nothing else, so it is
  linear. Random minutes (1 to 60) and penalties mean the route with the
  fewest roads rarely happens to be the cheapest.
- **After the run:** (to be filled in after the run)
