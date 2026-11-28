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
- **After the run** (2026-11-28 13:12, `results/results.csv`, fits in `results/fits.csv`):
  - Dijkstra: slope **1.165** (95% CI 1.10 to 1.23, R^2 0.999) and **0.209 s** at
    V = 16,000. Both inside the prediction, the slope at its upper edge. Right.
  - BFS: slope **1.136** (1.07 to 1.20), above the predicted 1.00 +- 0.10.
    Wrong: the time per road examined rose from 0.24 us at V = 1,000 to 0.33 us
    at 16,000. A BFS step is so cheap that growing the parent and queue lists
    and memory effects on larger lists become visible in the slope.
  - BFS was **8 to 10 times** faster than Dijkstra, not 3 to 6. Wrong: every
    Dijkstra step pays a push or pop on our Python heap (tuple comparisons and
    method calls), which costs about ten BFS steps.
  - Route quality: on the synthetic maps the fewest-roads route cost **1.00 to
    1.25 times** the cheapest (equal in 2 of 5 maps), not at least 1.2 every
    time. Wrong: the maps are a random tree plus V random roads, so the last
    location is only a few roads away and the fewest-roads route is often cheap
    too. On B2 the ratio was 1.00 to 1.17. The large gaps appear on maps built
    to separate the two: 10.9 times on trap 48, and 374 against 32 on Day 4 of
    the campaign on case 21-48.
  - B2 is not a growth experiment: the five cases have different shapes
    (corridors and grids) over only a three-fold range of V, so its fit is poor
    (R^2 0.73, slope CI -0.18 to 3.58). It confirms the speed on real maps.

---

## P-A1: Module A on pooled crates (Abuzar Ali)

- **Date and time:** 2026-11-28 00:40 (PKT), committed before the run.
- **Experiment:** `python -m src.exp_a`. DP knapsack against the ratio greedy
  on the first n crates of the pool of our tier-M sample, n = 125 to 2,000,
  capacity W = 30% of the pooled weight (so W grows with n).
- **Expected winner:** the greedy is much faster; the DP always reaches the
  best value, the greedy only nearly.
- **Numerical prediction:**
  - Log-log slope of the DP's time: **2.0 +- 0.2**. Greedy: **1.1 +- 0.15**.
  - DP at n = 2,000: about 12.6 million table cells and about **1.0 s, within
    +-50%**; the greedy below 0.05 s.
  - The greedy reaches **at least 98%** of the DP value at every size.
- **Reasoning:** the DP fills n x W cells and W is proportional to n here, so
  time grows like n^2. Mean crate weight is about 10.5 kg, so W is about
  6,300 at n = 2,000. The Day-1 check of case 21-46 filled 17.5 million cells
  in 1.3 s (about 75 ns per cell). The greedy is a merge sort, n log n. With
  hundreds of small crates the unused capacity left by the greedy is a tiny
  part of W, so it loses little; it only fails badly on traps such as case 47.
- **After the run** (2026-11-28 13:15, `results/results.csv`, fits in `results/fits.csv`):
  - DP: slope **1.964** (95% CI 1.95 to 1.98, R^2 1.000), inside 2.0 +- 0.2.
    At n = 2,000 the table had 11.8 million cells (W = 5,923: the mean crate
    weight was 9.9 kg, not 10.5) and took **0.92 s**, inside 1.0 s +- 50%:
    about 78 ns per cell, as on Day 1. Memory grew the same way, 12.2 MB of
    rows at n = 2,000. Right.
  - Greedy: slope **1.159** (1.13 to 1.19), inside 1.1 +- 0.15, and 7 ms at
    n = 2,000. Right.
  - The greedy reached **99.94% to 100%** of the DP value (exactly optimal at
    3 of 5 sizes). Right, and closer than we expected: with hundreds of crates
    of 1 to 20 kg the capacity it leaves unused is a few kg, worth little next
    to totals of 3,751 to 66,760. Nothing went wrong in this round; the
    greedy's weakness only shows on traps such as case 47 (55.6%).

---

## P-C1: Module C on pooled windows (Abuzar Ali)

- **Date and time:** 2026-11-28 00:40 (PKT), committed before the run.
- **Experiment:** `python -m src.exp_c`. Earliest finish (most windows) and
  the weighted interval DP (most value) against value first, on the first n
  windows of the pool of our tier-M sample, n = 500 to 8,000.
- **Expected winner:** earliest finish and the DP, both far faster than value
  first; the DP reaches the most value.
- **Numerical prediction:**
  - Slope of earliest finish and of the DP: **1.1 +- 0.15**. Value first:
    **1.8 +- 0.25**.
  - At n = 8,000: the DP about **0.1 s within a factor of 2**; value first
    between **1 and 6 s**.
  - Value first reaches **60% to 85%** of the DP value.
- **Reasoning:** both primary methods are a merge sort plus a linear pass
  (with a binary search per window for the DP), so n log n. Value first
  checks every candidate against the windows already kept, and the number
  kept grows with the pool (one day per case), so its checks grow like n^2,
  a little less because a check stops at the first overlap. Taking the most
  valuable window first blocks the cheaper windows that overlap it, which the
  DP can combine for more value.
- **After the run** (2026-11-28 13:19, `results/results.csv`, fits in `results/fits.csv`):
  - Earliest finish: slope **1.04** (0.66 to 1.41, R^2 0.963); DP: **1.15**
    (0.74 to 1.56, R^2 0.964). Inside 1.1 +- 0.15, but the intervals are wide:
    at n = 500 to 2,000 the runs take 3 to 19 ms and the IQR reaches 30% of the
    time (timer noise and garbage collection on Windows), so the fit is loose.
    DP at n = 8,000: **0.12 s**, inside the band. Right, weakly supported.
  - Value first: slope **1.69** (1.59 to 1.79), inside 1.8 +- 0.25. Right. But
    at n = 8,000 it took **0.35 s**, not 1 to 6 s. Wrong: it made 1.05 million
    checks, not about 6 million, because a check stops at the first overlap and
    most candidates overlap one of the valuable windows kept early.
  - Value first reached **74.6% to 86.5%** of the DP value, against 60% to 85%
    predicted. Mostly right; 86.5% at n = 1,000 is above the band.
  - Wrong winner at the smallest size: at n = 500 value first (3.1 ms) beat the
    DP (4.7 ms) and nearly matched earliest finish (2.9 ms). With few windows
    kept its check loop is short, while the DP pays a merge sort and a binary
    search per window. The crossover lies between 500 and 1,000 windows.

---

## P-D1: Module D on pooled alarms (Huzaifa Mudassar)

- **Date and time:** 2026-11-28 02:42 (PKT), committed before the run.
- **Experiment:** `python -m src.exp_d`. The binary heap against the sorted
  list on the first m alarms of the pool of our tier-L sample (ticks continue
  after each case), m = 1,000 to 16,000.
- **Expected winner:** the heap, at every size of this experiment.
- **Numerical prediction:**
  - Log-log slope of the heap's time: **1.1 +- 0.15**. Sorted list:
    **1.8 +- 0.3**.
  - Heap at m = 16,000: about **0.15 s within a factor of 2**; the sorted list
    **10 to 50 times slower** there.
  - The smoke check (m at most 800) already showed the list faster below
    about 600 alarms; we predict no crossover in the real sizes (m from 1,000).
- **Reasoning:** alarms arrive at 1.2 to 1.8 per tick and one leaves per tick,
  so the waiting queue grows in proportion to m (and carries over from one
  pooled case to the next). The heap pays O(log q) per push and pop, so time
  grows like m log m. The sorted list scans and shifts a part of the queue at
  every arrival, O(q) each, so time grows like m^2. For small queues the list
  is faster because its work is a few cheap list operations, while the heap
  compares tuples at every level.
- **After the run** (2026-11-28 13:23, `results/results.csv`, fits in `results/fits.csv`):
  - Heap: slope **1.03** (95% CI 0.77 to 1.30, R^2 0.981), inside 1.1 +- 0.15
    but with a wide interval: the small sizes are noisy (IQR 6.3 ms on a 15 ms
    run at m = 2,000). **0.178 s** at m = 16,000, inside the band. Right.
  - Sorted list: slope **1.82** (1.70 to 1.95), inside 1.8 +- 0.3, and **12.9
    times** slower than the heap at m = 16,000, inside 10 to 50. Right.
  - No crossover in the real sizes: at m = 1,000 the heap (11.6 ms) beat the
    list (14.3 ms), but only by 19%, so the crossover is just below 1,000, as
    the smoke check suggested. Right, narrowly.
  - The queue did grow with m: the longest queue went from 365 at m = 1,000 to
    5,117 at 16,000 (about 0.32 m), which is the reason for the list's m^2.
  - Not predicted: the list made 18 times more operations than the heap at
    m = 16,000 but was only 12.9 times slower, because its shifts run inside
    list.insert in C, much cheaper per move than a heap step in Python. Memory
    was the same for both (1.5 MB): the peak is the list of releases, not the
    queue.
