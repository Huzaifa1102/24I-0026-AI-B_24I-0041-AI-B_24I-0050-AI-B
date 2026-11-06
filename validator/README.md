# Validator

Checks `cases.xlsx` against the rules of Iteration 1 (Section 4, V1 to V8) and
prints PASS or the broken rules for every case. Every count, claim, length and
planted object is recomputed from the rows; no stored field is trusted, and no
code is shared with the generator.

From the repository root:

```
python validator/validate.py cases.xlsx --tests validator/tests --out validation_report.txt
```

`validator/tests/` holds two valid single-case copies (`valid_*.xlsx`) and
broken copies of each (`broken_*.xlsx`), made by
`python validator/tests/make_broken.py cases.xlsx`. The validator must accept
the valid copies and reject every broken one.

| File | Checks |
|---|---|
| `validate.py` | Reading the workbook, V1 (sheets, headers, cell types, sort order, case ids, tier, scenario), the report |
| `spec.py` | The rules: sheet layout, tiers, size ranges |
| `check_network.py` | Locations, roads, waves, targets, connectivity, network signature rules, trap 48, variety rule 2 |
| `check_crates.py` | Crates, capacity, crate signature rules, `cargo_opt`, traps 46 and 47, variety rule 1 |
| `check_events.py` | Windows, incidents, their signature rules, `window_count_opt`, `window_value_opt` |
| `check_pipeline.py` | Pipeline dimensions, drum prices, `drum_opt`, rations and the planted selection |
| `check_radio.py` | Radio log, pattern counts, `edit_bound`, radio signature rules, trap 49 |
| `check_planning.py` | Sites and planted tour, `tour_opt`, sensor cover, `cover_min`, safety rules and assignment, variety rule 3 |
| `check_variety.py` | Variety rule 4 (no two cases equal in a module of size 8 or more) |

The claims are checked with methods different from the generator's exhaustive
search (knapsack and rod-cutting tables, weighted interval scheduling,
Held-Karp, branching on edges for the cover), so the two programs check each
other.
