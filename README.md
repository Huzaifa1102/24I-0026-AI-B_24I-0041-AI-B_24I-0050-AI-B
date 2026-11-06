# LIFELINE - Algorithmic Relief-Command Engine

Design and Analysis of Algorithms project, FAST NUCES Islamabad.
Group 21, section AI-B (see `members.txt`).

## Iteration 1: data generation and algorithm selection

| Path | Content |
|---|---|
| `generator/` | Our program that writes `cases.xlsx` (50 cases) from the group seed |
| `validator/` | Our program that checks `cases.xlsx` and the broken copies in `validator/tests/` |
| `cases.xlsx` | The generated workbook (never edited by hand) |
| `validation_report.txt` | Output of the validator |
| `approach.md`, `approach.pdf` | The two-page approach note |
| `proposal.pdf` | The two-page algorithm-selection report and work division |
| `repository.txt`, `members.txt` | The repository link; names, roll numbers, sections and group number |

## Setup

Python 3.12 or newer.

```
python -m pip install -r requirements.txt
```

## Run

From the repository root:

```
python generator/generate.py --seed 21 --out cases.xlsx
python validator/validate.py cases.xlsx --tests validator/tests --out validation_report.txt
```

## Libraries

`openpyxl` reads and writes the Excel file and does nothing else. The Python
standard library is used for random numbers, sorting, `heapq` and `bisect` in
the generator's and validator's own checks. No algorithm of Iteration 2 is
implemented yet.
