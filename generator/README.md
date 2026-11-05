# Generator

Writes `cases.xlsx` (50 cases, 20 sheets) from our group seed, 21.

## Reproduce the file

From the repository root:

```
python generator/generate.py --seed 21 --out cases.xlsx
```

Requires Python 3.12+ and `openpyxl` (`python -m pip install -r requirements.txt`).
The same command always writes the same data: every random number comes from
a stream seeded with `"<seed>-<case number>-<module>"` (see `common.Case.rng`),
so one module never shifts the numbers of another.

## Files

| File | Writes |
|---|---|
| `generate.py` | Runs every module for cases 0 to 49 and writes the workbook |
| `common.py` | Sheet layout, tier ranges, the `Case` object |
| `writer.py` | The Excel writer (openpyxl, used only to write the file) |
| `network.py` | `locations`, `roads`, `waves`, the three targets; trap 48 |
| `crates.py` | `crates`, the capacity, claim `cargo_opt`; traps 46 and 47 |
| `radio.py` | `radio_log`, `radio_patterns`, `radio_reports`, `edit_bound`; trap 49 |
| `windows.py` | `windows`, claims `window_count_opt` and `window_value_opt` |
| `incidents.py` | `incidents` |
| `tour.py` | `sites`, `tour`, `tour_length`, claim `tour_opt` |
| `pipeline.py` | `pipeline_dims`, `drum_prices`, claim `drum_opt` |
| `sensors.py` | `sensor_edges`, `sensor_cover`, claim `cover_min` |
| `safety.py` | `safety_rules`, `safety_planted` |
| `rations.py` | `rations`, `rations_target` |

Each module exposes `generate(case)` and returns the rows of its sheets, its
columns of the `cases` sheet and, on tier S, its claims. The tier-S claims are
computed by exhaustive search.
