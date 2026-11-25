"""Network checks: locations, roads, waves and targets (V2, V3, V4), the
network signature rules (V7), trap 48 (V8) and variety rule 2 (V7)."""

import heapq

import spec


def check(case, fail):
    locs, roads, waves = case.sheets["locations"], case.sheets["roads"], case.sheets["waves"]
    V, E = len(locs), len(roads)
    lo, hi = spec.size_range(case.no, "locations")
    if not lo <= V <= hi:
        fail("V2", f"locations: V = {V}, allowed {lo} to {hi}")
    if not V - 1 <= E <= 3 * V:
        fail("V2", f"roads: E = {E}, allowed V - 1 = {V - 1} to 3V = {3 * V}")

    # Locations
    if [r[0] for r in locs] != list(range(V)):
        fail("V3", "locations: loc_id must run 0, 1, ..., V - 1")
    for loc, kind, penalty in locs:
        if kind not in ("D", "S", "H", "J") or penalty not in (0, 1, 2, 4, 6):
            fail("V2", f"locations: location {loc} has type {kind!r} and penalty {penalty}")
    types = [r[1] for r in locs]
    penalties = [r[2] for r in locs]
    if not locs or locs[0][1:] != ("D", 0):
        fail("V2", "locations: location 0 must be the HQ, type D with penalty 0")
    if "S" not in types or "H" not in types:
        fail("V2", "locations: at least one shelter (S) and one hospital (H) are needed")

    # Roads
    if [r[0] for r in roads] != list(range(E)):
        fail("V3", "roads: road_no must run 0, 1, ..., E - 1")
    adj = [[] for _ in range(V)]
    pairs = set()
    for no, u, v, minutes, cable in roads:
        if not 0 <= u < v < V:
            fail("V3", f"roads: road {no} joins {u} and {v}; ends must exist and u < v")
            continue
        if (u, v) in pairs:
            fail("V3", f"roads: road {no} repeats the pair {u}-{v}")
        pairs.add((u, v))
        if not (1 <= minutes <= 60 and 1 <= cable <= 100):
            fail("V2", f"roads: road {no} has minutes {minutes} and cable {cable}")
        adj[u].append((v, no, minutes))
        adj[v].append((u, no, minutes))

    # Targets: three distinct shelters or hospitals, not the HQ
    targets = [case.row[f"target_{i}"] for i in range(3)]
    if len(set(targets)) != 3 or not all(0 < t < V and types[t] in ("S", "H") for t in targets):
        fail("V3", f"cases: targets {targets} must be three distinct shelters or hospitals, not the HQ")
        targets = [t for t in targets if 0 <= t < V]

    # Connected before any closure
    hops = bfs(adj, 0)
    if V and -1 in hops:
        fail("V4", f"network: {hops.count(-1)} of {V} locations cannot be reached from the HQ before any closure")

    # Waves: disjoint, 1 to max(1, floor(E / 4)) roads each
    by_wave = {}
    for w, no in waves:
        if not 0 <= no < E:
            fail("V3", f"waves: wave {w} closes road {no}, which does not exist")
        by_wave.setdefault(w, []).append(no)
    if sorted(by_wave) != list(range(len(by_wave))):
        fail("V3", "waves: wave_no must run 0, 1, ...")
    if not 2 <= len(by_wave) <= 5:
        fail("V2", f"waves: {len(by_wave)} waves, allowed 2 to 5")
    limit = max(1, E // 4)
    for w, nos in sorted(by_wave.items()):
        if not 1 <= len(nos) <= limit:
            fail("V4", f"waves: wave {w} closes {len(nos)} roads, allowed 1 to {limit}")
    closed = [no for nos in by_wave.values() for no in nos]
    if len(closed) != len(set(closed)):
        fail("V4", "waves: some road is closed by two waves; waves must be disjoint")

    if case.signature:
        signature(case, fail, V, E, adj, types, penalties, hops, len(by_wave), set(closed), targets)
    if case.no == 48:
        trap_48(fail, adj, penalties, hops, targets)


def signature(case, fail, V, E, adj, types, penalties, hops, wave_count, closed, targets):
    s = case.scenario
    degree = f"average degree 2E/V = {2 * E / V:.2f}"
    if s == 1:
        if not 11 * V <= 10 * E <= 16 * V:
            fail("V7", f"Delta Flood: {degree}, needs 2.2 to 3.2")
        if 10 * sum(p >= 2 for p in penalties) < 4 * V:
            fail("V7", "Delta Flood: fewer than 40% of locations have penalty 2 or more")
    elif s == 2:
        if not (V <= E and 10 * E <= 13 * V):
            fail("V7", f"Mountain Earthquake: {degree}, needs 2.0 to 2.6")
    elif s == 3:
        if 4 * types.count("S") < V:
            fail("V7", "Coastal Cyclone: fewer than 25% of locations are shelters")
    elif s == 4:
        if 4 * E < 7 * V:
            fail("V7", f"Urban Flash Flood: {degree}, needs at least 3.5")
    elif s == 5:
        if 5 * E > 6 * V:
            fail("V7", f"Landslide Corridor: {degree}, needs at most 2.4")
        if max(len(a) for a in adj) > 4:
            fail("V7", "Landslide Corridor: a location has more than 4 roads")
        if max(hops) < V // 4:
            fail("V7", f"Landslide Corridor: farthest location is {max(hops)} roads from the HQ, needs {V // 4}")
        after = bfs(adj, 0, closed)
        if not any(after[t] == -1 for t in targets):
            fail("V7", "Landslide Corridor: with all waves closed every target is still reachable")
    if s in (1, 3, 5) and wave_count < 3:
        fail("V7", f"scenario {s}: {wave_count} waves, needs at least 3")


def trap_48(fail, adj, penalties, hops, targets):
    """A BFS from the location farthest from the HQ finds a real distance
    between two locations: a lower bound on the longest distance."""
    far = max(range(len(adj)), key=lambda v: hops[v])
    longest = max(bfs(adj, far))
    if longest < 500:
        fail("V8", f"trap 48: longest distance found is {longest} roads, needs at least 500")
    cheapest = dijkstra(adj, penalties, 0)
    fewest = fewest_roads_cost(adj, penalties, 0)
    if not any(2 * fewest[t] >= 3 * cheapest[t] for t in targets):
        fail("V8", "trap 48: no target whose fewest-roads routes all cost at least 1.5 times a cheapest route")


def check_workbook(cases, fail):
    """Variety rule 2: at least 5 tier-S cases have a target whose
    fewest-roads routes all cost more than a cheapest route."""
    found = 0
    for case in cases:
        if case.tier != "S":
            continue
        V = len(case.sheets["locations"])
        adj = [[] for _ in range(V)]
        for no, u, v, minutes, _ in case.sheets["roads"]:
            adj[u].append((v, no, minutes))
            adj[v].append((u, no, minutes))
        penalties = [r[2] for r in case.sheets["locations"]]
        cheapest = dijkstra(adj, penalties, 0)
        fewest = fewest_roads_cost(adj, penalties, 0)
        if any(fewest[case.row[f"target_{i}"]] > cheapest[case.row[f"target_{i}"]] for i in range(3)):
            found += 1
    if found < 5:
        fail("V7", f"variety rule 2: only {found} tier-S cases have a target whose fewest-roads routes "
                   "all cost more than a cheapest route, needs 5")


def bfs(adj, src, closed=frozenset()):
    """Roads from src to every location (-1 if unreachable), skipping closed roads."""
    hops = [-1] * len(adj)
    hops[src] = 0
    level = [src]
    while level:
        nxt = []
        for u in level:
            for v, no, _ in adj[u]:
                if hops[v] == -1 and no not in closed:
                    hops[v] = hops[u] + 1
                    nxt.append(v)
        level = nxt
    return hops


def dijkstra(adj, penalties, src):
    """Cheapest cost from src; the step u -> v costs minutes + penalty of v."""
    cost = [float("inf")] * len(adj)
    cost[src] = 0
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d != cost[u]:
            continue
        for v, _, minutes in adj[u]:
            if d + minutes + penalties[v] < cost[v]:
                cost[v] = d + minutes + penalties[v]
                heapq.heappush(heap, (cost[v], v))
    return cost


def fewest_roads_cost(adj, penalties, src):
    """Cheapest cost among routes with the fewest roads, level by level."""
    hops = bfs(adj, src)
    best = [float("inf")] * len(adj)
    best[src] = 0
    levels = {}
    for v, h in enumerate(hops):
        if h >= 0:
            levels.setdefault(h, []).append(v)
    for h in sorted(levels):
        for u in levels[h]:
            for v, _, minutes in adj[u]:
                if hops[v] == h + 1:
                    best[v] = min(best[v], best[u] + minutes + penalties[v])
    return best
