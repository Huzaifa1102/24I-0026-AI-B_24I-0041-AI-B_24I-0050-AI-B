"""Validation layer: checks the input of a decision module before it runs.

Each check returns a list of problems (empty when the input is usable), and
require() turns problems into an InvalidInput error. A module is therefore
never run on malformed data, and never returns a plausible-looking answer
built from it. Infeasible but valid inputs (no route, an empty queue, a
capacity too small for any crate) are not errors: the modules report them.
"""


class InvalidInput(Exception):
    def __init__(self, problems):
        super().__init__("; ".join(problems[:5]) + (f" (+{len(problems) - 5} more)" if len(problems) > 5 else ""))
        self.problems = problems


def require(problems):
    if problems:
        raise InvalidInput(problems)


def _is_int(value):
    return type(value) is int


def _first(problems, message):
    """Records one message per kind of problem, so a bad table stays readable."""
    if message.split(":")[0] not in {p.split(":")[0] for p in problems}:
        problems.append(message)


def check_crates(crates, capacity):
    """crates: rows (crate_id, cat, weight, value, expiry, serial)."""
    problems = []
    if not _is_int(capacity) or capacity < 0:
        problems.append(f"capacity: {capacity!r} must be a non-negative integer")
    seen = set()
    for row in crates:
        if len(row) != 6 or not all(_is_int(v) for v in row):
            _first(problems, f"crates: row {row!r} must hold 6 integers")
            continue
        crate_id, cat, weight, value = row[:4]
        if crate_id in seen:
            _first(problems, f"crates ids: crate_id {crate_id} is repeated")
        seen.add(crate_id)
        if weight < 1 or value < 0 or not 0 <= cat <= 4:
            _first(problems, f"crates values: crate {crate_id} has cat {cat}, weight {weight}, value {value}")
    return problems


def check_network(locations, roads, waves=(), targets=()):
    """locations: (loc_id, type, penalty); roads: (road_no, u, v, minutes, cable);
    waves: (wave_no, road_no); targets: location ids."""
    problems = []
    V = len(locations)
    if V == 0:
        return ["locations: the network has no locations"]
    if [row[0] for row in locations] != list(range(V)):
        problems.append("locations: loc_id must run 0, 1, ..., V - 1")
    for loc, kind, penalty in locations:
        if kind not in ("D", "S", "H", "J") or not _is_int(penalty) or penalty < 0:
            _first(problems, f"locations values: location {loc} has type {kind!r} and penalty {penalty!r}")
    road_nos = set()
    for row in roads:
        if len(row) != 5 or not all(_is_int(v) for v in row):
            _first(problems, f"roads: row {row!r} must hold 5 integers")
            continue
        no, u, v, minutes, cable = row
        if no in road_nos:
            _first(problems, f"roads ids: road_no {no} is repeated")
        road_nos.add(no)
        if not (0 <= u < V and 0 <= v < V) or u == v:
            _first(problems, f"roads ends: road {no} joins {u} and {v}")
        if minutes < 1 or cable < 0:
            _first(problems, f"roads values: road {no} has minutes {minutes} and cable {cable}")
    for wave, no in waves:
        if no not in road_nos:
            _first(problems, f"waves: wave {wave} closes road {no}, which does not exist")
    for t in targets:
        if not _is_int(t) or not 0 <= t < V:
            _first(problems, f"targets: target {t!r} is not a location")
    return problems


def check_windows(windows):
    """windows: (window_id, start, finish, value)."""
    problems = []
    seen = set()
    for row in windows:
        if len(row) != 4 or not all(_is_int(v) for v in row):
            _first(problems, f"windows: row {row!r} must hold 4 integers")
            continue
        wid, start, finish, value = row
        if wid in seen:
            _first(problems, f"windows ids: window_id {wid} is repeated")
        seen.add(wid)
        if not 0 <= start < finish or value < 0:
            _first(problems, f"windows values: window {wid} is {start}-{finish} with value {value}")
    return problems


def check_incidents(alarms):
    """alarms: (alarm_id, tick, priority), in arrival order."""
    problems = []
    seen = set()
    last = 0
    for row in alarms:
        if len(row) != 3 or not all(_is_int(v) for v in row):
            _first(problems, f"incidents: row {row!r} must hold 3 integers")
            continue
        aid, tick, priority = row
        if aid in seen:
            _first(problems, f"incidents ids: alarm_id {aid} is repeated")
        seen.add(aid)
        if tick < last:
            _first(problems, f"incidents order: alarm {aid} arrives at tick {tick}, before tick {last}")
        last = max(last, tick if _is_int(tick) else last)
        if tick < 0 or not 1 <= priority <= 10:
            _first(problems, f"incidents values: alarm {aid} has tick {tick} and priority {priority}")
    return problems


def check_case(case):
    """Every module input of a loaded case: {module letter: problems}."""
    info = case.info
    targets = [info.get(f"target_{i}") for i in range(3)]
    return {
        "A": check_crates(case.table("crates"), info.get("capacity")),
        "B": check_network(case.table("locations"), case.table("roads"), case.table("waves"), targets),
        "C": check_windows(case.table("windows")),
        "D": check_incidents(case.table("incidents")),
    }
