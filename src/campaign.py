"""Seven-day campaign coordinator (Section 7.4).

Each day the world of the case is changed by the calendar, then the four
modules decide in turn: Module B checks the destination is reachable and
chooses the route, Module A loads the truck (Days 1 to 6, only if the trip is
made), Module C chooses the rescue windows and Module D releases the alarms.
Every decision is checked against its constraints, and every module's
baseline is run on the same day for comparison.

Interpretation (README, "Clashes"): the player starts every day at the HQ
and Day 7 is called a one-way trip, so Days 1 to 6 are round trips to the
destination and back on the same map.
"""

from collections import Counter

from . import emergency, inventory, routing, scheduling, validation

# day, event, wave rule (None, a wave index, or "all"), destination
DAYS = [
    (1, "Normal", None, "target_0"),
    (2, "Storm", 0, "target_1"),
    (3, "Food shortage", 1, "target_2"),
    (4, "Dangerous area", 2, "target_0"),
    (5, "Medical emergency", 3, "target_1"),
    (6, "Flood", "all", "target_2"),
    (7, "Evacuation", "all", "target_0"),
]
VALUE_MULTIPLIER = {2: {3: 2}, 3: {0: 2}, 5: {2: 3}}  # day -> {crate category: multiplier}
EXTRA_ALARM = {2: 9, 5: 10}                            # day -> priority of the alarm added at tick 0


def world_of_day(case, day):
    """The inputs of every module on one day, after that day's changes."""
    _, event, wave_rule, destination = DAYS[day - 1]
    waves = {}
    for wave_no, road_no in case.table("waves"):
        waves.setdefault(wave_no, []).append(road_no)
    wave_ids = sorted(waves)
    if wave_rule is None or not wave_ids:
        closed = set()
    elif wave_rule == "all":
        closed = {r for roads in waves.values() for r in roads}
    else:
        closed = set(waves[wave_ids[wave_rule % len(wave_ids)]])

    roads = case.table("roads")
    if day == 2:  # minutes x 1.5, rounded up
        roads = [(no, u, v, (3 * m + 1) // 2, c) for no, u, v, m, c in roads]
    locations = case.table("locations")
    if day == 4:  # every penalty of 2 or more is doubled
        locations = [(i, t, 2 * p if p >= 2 else p) for i, t, p in locations]

    multiplier = VALUE_MULTIPLIER.get(day, {})
    crates = [(cid, w, v * multiplier.get(cat, 1)) for cid, cat, w, v, _, _ in case.table("crates")]
    windows = [w for w in case.table("windows") if (w[0] + day) % 5 != 0]
    alarms = list(case.table("incidents"))
    if day in EXTRA_ALARM:
        next_id = max((a[0] for a in alarms), default=0) + 1
        alarms = [(next_id, 0, EXTRA_ALARM[day])] + alarms
    return {"event": event, "destination": case.info[destination], "closed": closed,
            "locations": locations, "roads": roads, "crates": crates,
            "capacity": case.info["capacity"], "windows": windows, "alarms": alarms}


def run_day(case, day):
    """All decisions of one day, the constraints checked, and the baselines."""
    w = world_of_day(case, day)
    validation.require(validation.check_network(w["locations"], w["roads"], targets=[w["destination"]])
                       + validation.check_windows(w["windows"]) + validation.check_incidents(w["alarms"]))
    report = {"day": day, "event": w["event"], "destination": w["destination"],
              "closed_roads": len(w["closed"]), "checks": []}
    checks = report["checks"]

    # Module B: reachability and the route (round trip on Days 1 to 6)
    there = routing.plan(w["locations"], w["roads"], 0, w["destination"], w["closed"])
    report["reachable"] = len(there["reachable"])
    report["trip"] = there["cheapest"] is not None
    report["route"] = report["route_cost"] = report["baseline_route_cost"] = None
    if report["trip"]:
        legs = [there]
        if day <= 6:
            legs.append(routing.plan(w["locations"], w["roads"], w["destination"], 0, w["closed"]))
        report["route"] = there["cheapest"][1]
        report["route_cost"] = sum(leg["cheapest"][0] for leg in legs)
        report["baseline_route_cost"] = sum(leg["fewest"][2] for leg in legs)
        checks.append(("route uses only open roads and its cost adds up",
                       all(route_ok(w, leg["cheapest"]) for leg in legs)))

    # Module A: the load (Days 1 to 6, only if the trip is made)
    report["load_value"] = report["baseline_load_value"] = report["crates_loaded"] = None
    if report["trip"] and day <= 6:
        validation.require(validation.check_crates(
            [(c, 0, wt, v, 0, 10_000_000) for c, wt, v in w["crates"]], w["capacity"]))
        value, chosen = inventory.best_load(w["crates"], w["capacity"])
        report["load_value"], report["crates_loaded"] = value, len(chosen)
        report["baseline_load_value"] = inventory.ratio_greedy(w["crates"], w["capacity"])[0]
        weight = {c: wt for c, wt, _ in w["crates"]}
        checks.append(("load is within the capacity", sum(weight[c] for c in chosen) <= w["capacity"]))

    # Module C: the rescue windows
    most = scheduling.most_windows(w["windows"])
    value, chosen = scheduling.best_value(w["windows"])
    report["windows_available"] = len(w["windows"])
    report["most_windows"], report["window_value"], report["windows_staffed"] = len(most), value, len(chosen)
    report["baseline_window_value"] = scheduling.value_first(w["windows"])[0]
    available = {x[0]: x for x in w["windows"]}
    checks.append(("staffed windows are available and pairwise compatible",
                   compatible(available, most) and compatible(available, chosen)))

    # Module D: the alarm stream, one alarm per tick
    heap_ops, list_ops = Counter(), Counter()
    order = emergency.release_heap(w["alarms"], heap_ops)
    baseline_order = emergency.release_sorted_list(w["alarms"], list_ops)
    arrival = {a[0]: a[1] for a in w["alarms"]}
    waits = [t - arrival[a] for t, a in order]
    report["alarms"] = len(order)
    report["mean_wait"] = sum(waits) / len(waits) if waits else 0
    report["max_wait"] = max(waits, default=0)
    report["last_release_tick"] = order[-1][0] if order else None
    report["queue_ops"], report["baseline_queue_ops"] = sum(heap_ops.values()), sum(list_ops.values())
    ticks = [t for t, _ in order]
    checks.append(("one alarm per tick, each after its arrival, each once",
                   all(p < q for p, q in zip(ticks, ticks[1:])) and min(waits, default=0) >= 0
                   and len(set(a for _, a in order)) == len(w["alarms"])))
    checks.append(("release order equals the sorted-list baseline", order == baseline_order))
    return report


def route_ok(world, cheapest):
    cost, route = cheapest
    open_steps = {}
    for no, u, v, m, _ in world["roads"]:
        if no not in world["closed"]:
            open_steps[(u, v)] = open_steps[(v, u)] = m
    penalty = {i: p for i, _, p in world["locations"]}
    if any((u, v) not in open_steps for u, v in zip(route, route[1:])):
        return False
    return sum(open_steps[(u, v)] + penalty[v] for u, v in zip(route, route[1:])) == cost


def compatible(available, chosen):
    ws = sorted((available[i] for i in chosen), key=lambda x: x[1])
    return all(i in available for i in chosen) and all(a[2] <= b[1] for a, b in zip(ws, ws[1:]))


def run_campaign(case):
    return [run_day(case, day) for day, *_ in DAYS]


def format_report(case, days):
    """Readable text: for every day the input, the decisions, the constraints
    checked and the outcome, then primary against baseline over the week."""
    out = [f"Campaign on case {case.id} (tier {case.tier}, scenario {case.scenario})", ""]
    for r in days:
        out.append(f"Day {r['day']}: {r['event']}  ->  destination {r['destination']}, "
                   f"{r['closed_roads']} roads closed, {r['reachable']} locations reachable")
        if r["trip"]:
            hops = len(r["route"]) - 1
            out.append(f"  B route      cost {r['route_cost']} ({'one way' if r['day'] == 7 else 'round trip'}), "
                       f"{hops} roads out; baseline fewest-roads cost {r['baseline_route_cost']}")
        else:
            out.append("  B route      destination unreachable: trip skipped, no loading")
        if r["load_value"] is not None:
            out.append(f"  A load       value {r['load_value']} with {r['crates_loaded']} crates; "
                       f"baseline ratio greedy {r['baseline_load_value']}")
        out.append(f"  C windows    {r['windows_available']} available: most {r['most_windows']} windows; "
                   f"best value {r['window_value']} ({r['windows_staffed']} windows); "
                   f"baseline value-first {r['baseline_window_value']}")
        out.append(f"  D alarms     {r['alarms']} released, last at tick {r['last_release_tick']}, "
                   f"mean wait {r['mean_wait']:.1f}, max wait {r['max_wait']}; "
                   f"heap {r['queue_ops']} ops vs sorted list {r['baseline_queue_ops']}")
        for name, ok in r["checks"]:
            out.append(f"  check        {'PASS' if ok else 'FAIL'}  {name}")
        out.append("")
    t = totals(days)
    out.append("Week, primary against baseline:")
    out.append(f"  trips made {t['trips']} of 7; route cost {t['route_cost']} vs {t['baseline_route_cost']} "
               f"(fewest roads); load value {t['load_value']} vs {t['baseline_load_value']} (ratio greedy)")
    out.append(f"  window value {t['window_value']} vs {t['baseline_window_value']} (value first); "
               f"queue operations {t['queue_ops']} vs {t['baseline_queue_ops']} (sorted list)")
    out.append(f"  all constraint checks passed: {t['all_checks']}")
    return "\n".join(out)


def totals(days):
    def add(key):
        return sum(r[key] for r in days if r[key] is not None)
    return {"trips": sum(r["trip"] for r in days),
            "route_cost": add("route_cost"), "baseline_route_cost": add("baseline_route_cost"),
            "load_value": add("load_value"), "baseline_load_value": add("baseline_load_value"),
            "window_value": add("window_value"), "baseline_window_value": add("baseline_window_value"),
            "queue_ops": add("queue_ops"), "baseline_queue_ops": add("baseline_queue_ops"),
            "all_checks": all(ok for r in days for _, ok in r["checks"])}
