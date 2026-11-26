"""Data loader: reads the master dataset (one CSV per table) into Case objects.

The CSVs are large (incidents.csv has 3.2 million rows), so a table is read
once per call and only the rows of the requested cases are kept.
"""

import csv
import hashlib
import os

MASTER_VERSION = "master_release_v1"
# data/master in the repository, unless the LIFELINE_DATA environment variable names another folder
DEFAULT_DIR = os.environ.get("LIFELINE_DATA") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "master")
GROUP_SEED = 21

# Table -> its columns after case_id (the master adds group_no, orig_case_id).
COLUMNS = {
    "cases": ["group_seed", "case_no", "tier", "scenario", "capacity", "target_0", "target_1", "target_2",
              "edit_bound", "tour_length", "sensor_nodes", "sensor_k", "safety_vars", "rations_target"],
    "crates": ["crate_id", "cat", "weight", "value", "expiry", "serial"],
    "locations": ["loc_id", "type", "penalty"],
    "roads": ["road_no", "u", "v", "minutes", "cable"],
    "waves": ["wave_no", "road_no"],
    "radio_log": ["part", "text"],
    "radio_patterns": ["pattern_no", "pattern", "count"],
    "radio_reports": ["report_a", "report_b"],
    "windows": ["window_id", "start", "finish", "value"],
    "incidents": ["alarm_id", "tick", "priority"],
    "sites": ["site_no", "x", "y"],
    "tour": ["step", "site_no"],
    "pipeline_dims": ["idx", "dim"],
    "drum_prices": ["length", "price"],
    "sensor_edges": ["u", "v"],
    "sensor_cover": ["node"],
    "safety_rules": ["rule_no", "lit_1", "lit_2", "lit_3"],
    "safety_planted": ["switch", "value"],
    "rations": ["item", "value", "planted"],
    "claims": ["cargo_opt", "window_count_opt", "window_value_opt", "drum_opt", "tour_opt", "cover_min"],
}
TEXT = {"tier", "type", "text", "pattern", "report_a", "report_b"}
EXTRA = ["group_no", "orig_case_id"]


class DataError(Exception):
    """The master dataset is missing, incomplete or not in the expected format."""


class Case:
    """One case: its row of the cases table (info) and its rows of every
    other table, as tuples in file order without case_id."""

    def __init__(self, info):
        self.info = info
        self.id = info["case_id"]
        self.tier = info["tier"]
        self.scenario = info["scenario"]
        self.tables = {}

    def table(self, name):
        return self.tables.get(name, [])

    def __repr__(self):
        return f"Case({self.id}, tier {self.tier}, scenario {self.scenario})"


def _path(data_dir, table):
    path = os.path.join(data_dir, f"{table}.csv")
    if not os.path.exists(path):
        raise DataError(f"{path} not found; download {MASTER_VERSION} into {data_dir} (see data/README.md)")
    return path


def _value(column, text):
    if column in TEXT:
        return text
    try:
        return int(text)
    except ValueError:
        return text  # left for the validation layer to reject


def _rows(data_dir, table, wanted=None):
    """Yields (case_id, data tuple) for the rows of a table, only those of the
    wanted case ids if given (other rows are skipped before any conversion)."""
    with open(_path(data_dir, table), newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        expected = ["case_id"] + COLUMNS[table] + EXTRA
        if header != expected:
            raise DataError(f"{table}.csv: header {header} differs from {expected}")
        columns = COLUMNS[table]
        width = len(columns)
        for row in reader:
            if wanted is None or row[0] in wanted:
                yield row[0], tuple(_value(c, t) for c, t in zip(columns, row[1:1 + width]))


def case_index(data_dir=DEFAULT_DIR):
    """The cases table in master order, as a list of dicts."""
    index = []
    for case_id, values in _rows(data_dir, "cases"):
        info = dict(zip(COLUMNS["cases"], values))
        info["case_id"] = case_id
        index.append(info)
    return index


def load_cases(case_ids, tables=None, data_dir=DEFAULT_DIR, index=None):
    """Loads the given cases. tables limits which tables are read (all by default)."""
    wanted = list(dict.fromkeys(case_ids))
    index = index if index is not None else case_index(data_dir)
    by_id = {info["case_id"]: info for info in index}
    missing = [c for c in wanted if c not in by_id]
    if missing:
        raise DataError(f"case_id not in {MASTER_VERSION}: {missing[:5]}")
    cases = {c: Case(by_id[c]) for c in wanted}
    for table in tables or [t for t in COLUMNS if t != "cases"]:
        for case in cases.values():
            case.tables[table] = []
        for case_id, values in _rows(data_dir, table, cases):
            cases[case_id].tables[table].append(values)
    return cases


def sample(index, tier, n=None, seed=GROUP_SEED):
    """Section 4.3: the cases of a tier at positions s mod 7, s mod 7 + 7, ...
    in master order, the first n of them (all if n is None)."""
    ids = [info["case_id"] for info in index if info["tier"] == tier][seed % 7::7]
    return ids if n is None else ids[:n]


def verify(data_dir=DEFAULT_DIR):
    """Checks every file against CHECKSUMS.txt; returns the list of problems."""
    problems = []
    listing = os.path.join(data_dir, "CHECKSUMS.txt")
    if not os.path.exists(listing):
        return [f"{listing} not found"]
    with open(listing, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for line in lines:
        if not line.strip():
            continue
        expected, name = line.split()
        path = os.path.join(data_dir, name)
        if not os.path.exists(path):
            problems.append(f"{name}: missing")
            continue
        digest = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                digest.update(block)
        if digest.hexdigest() != expected:
            problems.append(f"{name}: checksum differs")
    return problems
