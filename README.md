# LIFELINE - Algorithmic Relief-Command Engine

Design and Analysis of Algorithms project, FAST NUCES Islamabad.
Group 21, section AI-B: Ahmed Raza (24I-0026), Abuzar Ali (24I-0041),
Huzaifa Mudassar (24I-0050). Repository link in `repository.txt`.

## Layout

| Path | Content |
|---|---|
| `src/` | The engine: data loader (`loader.py`), validation layer (`validation.py`), decision modules A to D, campaign coordinator (`campaign.py`), command line (`main.py`), experiment scripts (`exp_a.py` to `exp_d.py`), harness (`bench.py`), pooling (`pooling.py`), plots (`plots.py`) |
| `tests/` | Unit, integration, reference and fault-injection tests (`python -m unittest discover -s tests -t .`) |
| `results/` | `results.csv`, `fits.csv`, `plots/`, campaign outputs in `results/campaign/` |
| `prediction_log.md` | Predictions written and committed before each experiment round, with what we got wrong after it |
| `data/` | Master dataset version and checksums (`data/README.md`); our Iteration 1 files in `data/iteration1/` |
| `proposal/` | `proposal.pdf`, the Iteration 1 algorithm-selection report |
| `report.pdf` | The final project report |
| `ui/` | The web interface (bonus) |

## Setup and dependencies

- Python 3.12 or newer: `python -m pip install -r requirements.txt`
- `openpyxl` reads and writes Excel files (Iteration 1 only). `numpy` and `scipy`
  are used only to fit growth curves, and `matplotlib` only to draw plots. No
  library performs a decision algorithm: the knapsack DP, Dijkstra, BFS, the
  interval scheduling methods, the binary heap and the merge sort are our own
  code. The Python standard library is used for CSV reading, random numbers in
  the synthetic maps, `heapq` only inside a deliberately faulty Dijkstra in the
  fault-injection tests, and `sorted` only in the harness, the synthetic-map
  builder and the test references.
- The master dataset `master_release_v1` (Kaggle) must be unzipped into
  `data/master/` (see `data/README.md`), or its folder named in the
  environment variable `LIFELINE_DATA`.

## Run

From the repository root:

```
python -m src.main verify                                # check the dataset against its checksums
python -m src.main campaign --out results/campaign       # the seven-day campaign on our five cases
python -m src.main campaign 21-40                        # the campaign on any case
python -m src.exp_a; python -m src.exp_b; python -m src.exp_c; python -m src.exp_d
python -m src.plots                                      # results.csv, fits.csv and the plots
python -m unittest discover -s tests -t .                # every test
```

Every random number has a fixed seed (the group seed 21), so every command
gives the same output on the same data.

## Web interface (bonus)

```
python -m ui.server          # opens http://localhost:8021 in the browser
```

Load any case of the master dataset, then run Module A (truck load against
the capacity), B (route on today's map, drawn as a chain of locations), C (a
timeline of the staffed windows), D (queue length over time and the first
releases) or the whole seven-day campaign. Each result is shown next to its
baseline. Buttons show "Running..." while the engine works, and wrong input
or an unreachable destination gets a plain message instead of a crash. A link
such as `http://localhost:8021/?case=21-48&tab=E` opens a case and runs a tab
directly. The interface is a thin layer (`ui/server.py`, standard library
only, and `ui/index.html`) over the same engine code as the command line.

## Problem definitions

- **A. Relief inventory (0/1 knapsack).** Input: n crates with integer weight
  w_i >= 1 and value v_i (after the day's multiplier), capacity W. Output: a set
  of whole crates with total weight at most W. Objective: maximum total value.
- **B. Route planning (single-source shortest paths).** Input: V locations, E
  roads, source HQ, today's closed roads. The step u -> v costs minutes(u, v) +
  penalty(v). Output: a cheapest route and its cost, or "no route"; the set of
  reachable locations; the fewest-roads route found level by level visiting
  neighbours in ascending id. Objective: minimum cost.
- **C. Rescue scheduling (interval scheduling).** Input: n windows with start,
  finish and value. Output: pairwise compatible windows, touching allowed.
  Objective: the most windows, or the most total value.
- **D. Emergency queue (priority queue).** Input: m alarms with arrival tick and
  priority. Output: the release order, one alarm per tick, always the most
  urgent alarm present (priority descending, then tick, then alarm_id).

## Algorithms, and the proposal

| Module | Primary | Baseline | Proposal |
|---|---|---|---|
| A | DP over the capacity, O(nW) time and O(nW) bytes to recover the crates | Ratio greedy by exact cross-multiplication, O(n log n) | Retained |
| B | Dijkstra on our binary heap, O((V + E) log V); BFS for reachability and fewest roads, O(V + E) | Driving the BFS fewest-roads route | Retained; Dijkstra skips stale heap entries instead of decreasing keys (same bound, simpler heap) |
| C | Earliest finish for the most windows, O(n log n); weighted interval DP with binary search for the most value, O(n log n) | Highest value first, O(n^2) checks | Retained |
| D | Binary min-heap on (-priority, tick, alarm_id), O(m log m) | Sorted list with insertion, O(m^2) | Retained |

Added after the proposal: our own bottom-up merge sort (`src/sorting.py`)
for every ordering, so no library sort runs inside an evaluated algorithm.
No algorithm choice was changed.

## Measurement

- Hardware and software: 12th Gen Intel Core i5-1245U (10 cores, 12 threads),
  15.6 GB RAM, Windows 11 Pro, CPython 3.12.7. All experiments ran on this one
  machine, single-threaded.
- Time: one discarded warm-up run, then the median of 5 runs with the
  interquartile range (`time.perf_counter`), data loading excluded.
- Memory: the peak of new allocations during one extra run (`tracemalloc`),
  i.e. memory beyond the input. A run longer than 5 minutes is recorded as DNF.
- Growth: least squares on log(time) against log(size), with the slope, its 95%
  confidence interval, R^2 and the largest relative error (`results/fits.csv`).

Operation counts (`ops` in `results.csv`; preprocessing such as building the
adjacency lists is counted separately and not included):

| Family | Module | What `ops` counts |
|---|---|---|
| Selection and tabulation | A, DP | table cells computed |
| Ordering | A, greedy; C | key comparisons in the merge sort (and binary search for the C DP) |
| Selection | C, value first | compatibility checks against kept windows |
| Map exploration and routes | B | Dijkstra: relaxations attempted; BFS: edges examined |
| Queues | D | key comparisons plus element moves (a swap counts as 2; list shifts as moves) |

## Testing

`python -m unittest discover -s tests -t .` runs every test (about 25 s with
the dataset; tests that need the dataset are skipped without it):

- Unit tests on hand-made inputs, including boundary cases (empty input,
  capacity 0, touching windows, unreachable targets, ties).
- Reference tests: Module A against exhaustive search and against `cargo_opt`
  of all 1,429 tier-S master cases; Module C against exhaustive search and the
  two window claims of all tier-S cases; Module B against Bellman-Ford under
  road closures; Module D against a brute-force scan.
- Invariants on every output: routes use open roads and their cost adds up,
  loads respect the capacity, staffed windows are compatible, alarms leave one
  per tick after arriving.
- Trap cases of the master: 47 (greedy at most 60%), 48 (fewest roads at least
  1.5 times the cheapest), 46 and 49 inside the module samples.
- Integration tests of the campaign, and malformed inputs rejected by the
  validation layer.
- Fault injection (`tests/test_faults_*.py`): 8 deliberate faults (wrong tie
  rules in B and D, wrong step cost in B, missing validation check, wrong DP
  boundary, touching windows treated as overlapping, a heap without sift-down,
  a missing arrival check); for each, the test suite fails.

## Clashes and interpretations

- The campaign says the player starts each day at the HQ and calls only Day 7
  a one-way trip, so Days 1 to 6 are round trips (HQ to destination and back on
  the same day's map) and Day 7 is one way.
- An alarm added by the calendar (Days 2 and 5) gets the next free alarm_id.
- When no alarm is waiting, the queue jumps to the next arrival tick instead of
  releasing nothing for many ticks; the release order is unchanged.
- Value multipliers are whole numbers, so floor(base value x multiplier) is exact.

## Results in brief

All rounds finished (no DNF or FAIL); full rows in `results/results.csv`, fits in
`results/fits.csv`, plots in `results/plots/`, campaign reports in
`results/campaign/`, and every prediction with what we got wrong in
`prediction_log.md`.

| Experiment | Primary | Baseline |
|---|---|---|
| A1, n = 2,000 crates | DP 0.92 s, slope 1.96, optimal | greedy 0.007 s, slope 1.16, 99.94% to 100% of optimal |
| B1, V = 16,000 locations | Dijkstra 0.21 s, slope 1.17 | BFS 0.021 s, slope 1.14; its route costs up to 1.25 times more |
| C1, n = 8,000 windows | DP 0.12 s, slope 1.15 | value first 0.35 s, slope 1.69, 74.6% to 86.5% of the best value |
| D1, m = 16,000 alarms | heap 0.18 s, slope 1.03 | sorted list 2.30 s, slope 1.82 |

The campaign ran on five cases (tiers S, M, L, the trap case 1-46 and our trap
21-48, the deliberately difficult scenario): every constraint check passed on
every day. On 21-48 the fewest-roads route costs 374 against 32 for Dijkstra on
Day 4, and the week's route cost is 738 against 78.

## Recommendation (Problem N)

For the lead designer of the relief command.

**Module B, route planning: ship Dijkstra on a binary heap, with BFS only for
the reachability check.** Evidence: B1 takes 0.21 s at 16,000 locations and
grows like V log V (slope 1.17, 95% CI 1.10 to 1.23); it agrees with
Bellman-Ford on every tested map with closures (`tests/test_routing.py`); and
driving the fewest-roads route instead costs up to 1.25 times more on random
maps, 10.9 times more on the trap-48 maps and 374 against 32 on Day 4 of the
campaign on 21-48. Assumption: every step costs more than zero (minutes at
least 1, penalties at least 0, also after the Storm and Dangerous-area
changes). It would be wrong if a step could cost zero or less, for example a
reward for passing a depot: then Dijkstra can settle a location too early.
Measure the smallest step cost after each day's changes; if it is ever 0 or
below, switch to Bellman-Ford.

**Module A, relief inventory: ship the DP knapsack.** Evidence: in A1 it is
optimal at every size and takes 0.92 s for 2,000 crates and a capacity of
5,923 (slope 1.96, as n x W predicts); it matches `cargo_opt` on all 1,429
tier-S master cases; the ratio greedy gets only 55.6% on trap 47. On ordinary
data the greedy came within 0.06% (A1), so it is a fair fallback when time is
short and no trap is suspected. Assumption: weights are whole kilograms and
n x W cells fit in time and memory (about 78 ns and one byte per cell). It
would be wrong if weights were measured finely (grams) or the capacity grew to
hundreds of thousands: the table would need seconds to minutes and gigabytes.
Measure n x W before loading; above about 10^8 cells (8 s, 100 MB) use the
greedy with a bound, or branch and bound.

**Module C, rescue scheduling: ship earliest finish for the most windows and
the weighted interval DP for the most value.** Evidence: in C1 the DP takes
0.12 s for 8,000 windows (slope 1.15) and matches `window_value_opt` on all
tier-S master cases (earliest finish matches `window_count_opt`); value first
reaches only 74.6% to 86.5% of the best value. Assumption: one rescue team, and
two windows conflict only by overlapping in time. It would be wrong if several
teams worked in parallel or travel time separated windows: then compatibility
depends on more than start and finish and the DP's order breaks. Measure the
number of teams and the gap needed between windows; if either is above one
team or zero minutes, the problem has changed.

**Module D, emergency queue: ship the binary heap.** Evidence: in D1 it
releases 16,000 alarms in 0.18 s and grows like m log m (slope 1.03), while the
sorted list takes 2.30 s and grows like m^2 (slope 1.82); both give the same
order, checked against a brute-force scan (`tests/test_emergency.py`). The
reason is the backlog: alarms arrive at 1.2 to 1.8 per tick and only one is
answered, so the queue reaches about a third of all alarms (5,117 of 16,000).
Assumption: an alarm's priority never changes while it waits, and the queue is
long. It would be wrong if arrivals fell below one per tick: the queue stays
short and the plain list is as fast (it beat the heap on the small tier-S case
of the campaign, 1,331 operations against 3,410). It would also be wrong if
priorities could change while waiting: then an indexed heap with a
decrease-key operation is needed. Measure the longest queue each day; below
about a thousand waiting alarms the choice does not matter.

**Three failure modes of the whole engine, most worrying first:**

1. **The alarm backlog.** In every tier-M and tier-L case alarms arrive faster
   than one per tick, so waits grow without limit (mean wait 678 ticks on
   21-48). The queue only decides the order; no algorithm here can shorten the
   wait. Watch: the longest queue and the mean wait per day.
2. **Destinations cut off by the floods.** After the waves close, many targets
   cannot be reached: the tier-L case 1-40 and the trap case 1-46 made one
   trip in seven days, and 17 of 35 trips were skipped over our five cases. The
   engine reports it correctly but cannot help. Watch: the number of reachable
   locations each day.
3. **The cost of the knapsack table.** It grows with n x W; a day with
   thousands of crates and a capacity in the tens of thousands takes seconds
   and grows quickly with finer weights. Watch: n x W before loading.

## Known limitations

- Pure Python: the knapsack table costs about 78 ns per cell, so a day with
  thousands of crates and a capacity of tens of thousands takes seconds.
- Module B builds the adjacency lists again for every trip; a campaign with
  many trips a day would reuse them.
- The web interface runs only on the local computer and loads one case at a time.
