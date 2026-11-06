# LIFELINE approach note - Group 21, section AI-B

## 1. From story to numbers

Every size is drawn uniformly from its tier range and every capacity is 25% to 50% of the total crate weight ("a truck that is too small"). The choices below are what changes between the case studies. Maps sit on a grid where roads join neighbouring cells: a random spanning tree keeps them connected and extra roads add alternatives.

- **Delta Flood.** "A flat delta of small villages joined by raised roads": grid without diagonals, average degree aimed at 2.3 to 3.1, roads of 5 to 40 minutes. "Roads go under water in waves": 3 to 5 waves, and 45% to 60% of locations are flooded (penalty 2, 4 or 6; the rest 0 or 1). "Food and water matter most": 60% to 75% of crates.
- **Mountain Earthquake.** "A few roads and almost no alternatives": degree 2.05 to 2.5, long roads of 10 to 60 minutes. "The injured need medicine and tools": 50% to 65% of crates. "Bursts of urgent calls follow each aftershock": 2 to 5 aftershocks, with 30% to 50% of alarms moved to the 3 ticks after one, at priority 8 to 10; other priorities lean high.
- **Coastal Cyclone.** "A port city and fishing villages": grid with diagonals, degree 2.4 to 3.4, and 30% to 40% shelters. "Rescue windows are short and overlap": 5 to 60 minutes, packed around n/6 moments of the day (mean overlap measured from 3.0 to 71.0 other windows). "The radio is full of noise": each symbol is replaced with chance 15%, and one static burst holds all 38 symbols.
- **Urban Flash Flood.** "Many alternative routes": grid with diagonals, degree 3.7 to 5.0, short blocks of 1 to 15 minutes. "Calls arrive faster than anyone can answer them": 1.55 to 1.75 alarms per tick. "Rare equipment is available": 12% to 20% rare crates.
- **Landslide Corridor.** "A single mountain highway": 60% of locations lie on one path with the HQ at its end, villages hang off it, a few short loops are added, and no location has more than 4 roads. "A collapse cuts off whole communities": one wave always closes a road whose loss cuts off a target.
- **Outbreak Camp.** "Medicine and water count": 60% to 75% of crates. "Supplies spoil": 55% to 70% of crates expire by hour 300. "Radio beacons repeat the same messages": most of the log is repeats of SOS_, so S passes 25% of the log.

## 2. Planted objects and claims

All randomness comes from a stream seeded with the group seed, the case number and the module name, so one module never shifts another.

- **Tour.** The nearest-neighbour tour from site 0, improved by 2-opt. It is a permutation by construction, and 2-opt only accepts shorter tours, so on tiers L and X it is never longer than nearest neighbour. tour_length is computed from the final order.
- **Cover.** k nodes are chosen first, and every edge is created with at least one end among them, so the cover touches every edge. Each other node gets one edge into the cover.
- **Safety.** A random assignment is drawn first, and a random rule is kept only if that assignment satisfies it. Variety rule 3 comes from three ratio bands used in turn over the 26 cases of tiers M and L, giving 9, 9 and 8 cases.
- **Rations.** A random subset is marked planted, and rations_target is defined as its sum.
- **edit_bound.** report_b is report_a after k random edits, and edit_bound = k. Each edit changes the distance by at most 1, so k is never below the true distance.
- **Pattern counts.** Counted on the final log, overlaps included. Patterns of length 2 to 12 are cut from the log, so they occur; lengths 20 and 40 are cut with one symbol changed, and we redraw until at least one pattern does not occur.
- **Claims (tier S).** Exhaustive search: every load that fits, every compatible window chain, every way to cut the drum, every site order, and node sets from smallest upwards. The validator recomputes them with different methods (knapsack and rod-cutting tables, earliest-finish greedy, weighted interval DP, Held-Karp, branching on edges), so the two programs check each other.
- **Variety rules 1 and 2.** Even tier-S cases redraw crates until the ratio greedy loses; odd tier-S cases redraw the map until a cheaper non-fewest route exists. We measure 13 tier-S cases for each rule (5 are needed).
