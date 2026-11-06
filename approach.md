# LIFELINE approach note - Group 21, section AI-B

## 1. From story to numbers

Every size is drawn uniformly from its tier range and every capacity is 25% to 50% of the total crate weight ("a truck that is too small"). The choices below are what changes between the case studies. Maps sit on a grid where roads join neighbouring cells: a random spanning tree keeps them connected and extra roads add alternatives.

- **Delta Flood.** "A flat delta of small villages joined by raised roads": grid without diagonals, average degree aimed at 2.3 to 3.1, roads of 5 to 40 minutes. "Roads go under water in waves": 3 to 5 waves, and 45% to 60% of locations are flooded (penalty 2, 4 or 6; the rest 0 or 1). "Food and water matter most": 60% to 75% of crates.
- **Mountain Earthquake.** "A few roads and almost no alternatives": degree 2.05 to 2.5, long roads of 10 to 60 minutes. "The injured need medicine and tools": 50% to 65% of crates. "Bursts of urgent calls follow each aftershock": 2 to 5 aftershocks, with 30% to 50% of alarms moved to the 3 ticks after one, at priority 8 to 10; other priorities lean high.
- **Coastal Cyclone.** "A port city and fishing villages": grid with diagonals, degree 2.4 to 3.4, and 30% to 40% shelters. "Rescue windows are short and overlap": 5 to 60 minutes, packed around n/6 moments of the day (mean overlap measured from 3.0 to 71.0 other windows). "The radio is full of noise": each symbol is replaced with chance 15%, and one static burst holds all 38 symbols.
- **Urban Flash Flood.** "Many alternative routes": grid with diagonals, degree 3.7 to 5.0, short blocks of 1 to 15 minutes. "Calls arrive faster than anyone can answer them": 1.55 to 1.75 alarms per tick. "Rare equipment is available": 12% to 20% rare crates.
- **Landslide Corridor.** "A single mountain highway": 60% of locations lie on one path with the HQ at its end, villages hang off it, a few short loops are added, and no location has more than 4 roads. "A collapse cuts off whole communities": one wave always closes a road whose loss cuts off a target.
- **Outbreak Camp.** "Medicine and water count": 60% to 75% of crates. "Supplies spoil": 55% to 70% of crates expire by hour 300. "Radio beacons repeat the same messages": most of the log is repeats of SOS_, so S passes 25% of the log.
