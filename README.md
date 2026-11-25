# LIFELINE - Algorithmic Relief-Command Engine

Design and Analysis of Algorithms project, FAST NUCES Islamabad.
Group 21, section AI-B (see `members.txt`).

## Layout

| Path | Content |
|---|---|
| `src/` | The engine: data loader, validation layer, decision modules, campaign coordinator |
| `data/` | Master dataset version and checksums (`data/README.md`); our Iteration 1 files in `data/iteration1/` |
| `proposal/` | `proposal.pdf`, the Iteration 1 algorithm-selection report |
| `repository.txt`, `members.txt` | The repository link; names, roll numbers, sections and group number |

## Setup

Python 3.12 or newer.

```
python -m pip install -r requirements.txt
```

Download the master dataset (`master_release_v1`) from Kaggle into `data/master/`
as described in `data/README.md`, then check it:

```
python -m src.main verify
```

## Run

From the repository root:

```
python -m src.main samples          # our samples of each tier (seed 21)
python -m src.main info 21-40       # one case and the validation of its module inputs
```
