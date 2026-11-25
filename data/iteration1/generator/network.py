"""Network module: locations, roads, closure waves and the three targets.

Also builds the shortest-looks-cheapest trap (case 48). The cost of the step
u -> v is minutes(u, v) + penalty(v).
"""

import heapq
from collections import deque

PENALTIES = (0, 1, 2, 4, 6)
PENALTY_WEIGHTS = (35, 25, 20, 12, 8)

# Story -> (average degree 2E/V to aim for, grid with diagonals?)
SHAPE = {
    1: ((2.3, 3.1), False),  # Delta: flat delta of small villages joined by raised roads
    2: ((2.05, 2.5), False), # Earthquake: a few roads and almost no alternatives
    3: ((2.4, 3.4), True),   # Cyclone: a port city and fishing villages
    4: ((3.7, 5.0), True),   # Urban: a dense city with many alternative routes
    6: ((2.4, 3.2), True),   # Outbreak: a relief camp
}
# Story -> road minutes: long mountain roads, short city blocks.
MINUTES = {1: (5, 40), 2: (10, 60), 3: (3, 30), 4: (1, 15), 5: (10, 60), 6: (2, 20)}


def generate(case):
    rng = case.rng("network")
    for _ in range(5000):
        net = shortest_looks_cheapest_trap(case, rng) if case.case_no == 48 else build(case, rng)
        if net is not None:
            break
    else:
        raise RuntimeError(f"{case.case_id}: no network met the rules")
    types, penalties, roads, targets, waves = net
    return {
        "sheets": {
            "locations": [(i, types[i], penalties[i]) for i in range(len(types))],
            "roads": [(no, u, v, m, c) for no, (u, v, m, c) in enumerate(roads)],
            "waves": [(w, r) for w, wave in enumerate(waves) for r in wave],
        },
        "fields": {"target_0": targets[0], "target_1": targets[1], "target_2": targets[2]},
    }


def build(case, rng):
    """One attempt at a normal case; returns None if a rule is not met."""
    story = case.scenario
    V = case.size("locations", rng)
    lo, hi = edge_bounds(case, V)
    if story == 5:
        edges = corridor(rng, V, hi)
        hq = 0
    else:
        edges = grid_graph(rng, V, lo, hi, *SHAPE[story])
        hq = rng.randrange(V)
    roads = make_roads(rng, relabel(rng, V, edges, hq), story)
    types = assign_types(case, rng, V)
    penalties = assign_penalties(case, rng, V)
    targets = rng.sample([i for i in range(V) if types[i] in "SH"], 3)
    adj = adjacency(V, roads)

    forced = None
    if case.signature and story == 5:
        # Landslide: the HQ is at the mouth of a long gorge ...
        if max(bfs_hops(adj, 0)) < V // 4:
            return None
        # ... and one collapse cuts off a target.
        forced = find_cut(rng, adj, targets)
        if forced is None:
            return None
    # Variety rule 2: on the odd tier-S cases some target has a route with
    # more roads that is cheaper than every fewest-roads route.
    if case.tier == "S" and case.case_no % 2 == 1:
        cheapest = dijkstra(adj, penalties, 0)
        fewest = fewest_roads_cost(adj, penalties, 0)
        if not any(fewest[t] > cheapest[t] for t in targets):
            return None
    waves = make_waves(case, rng, len(roads), forced)
    return types, penalties, roads, targets, waves


def edge_bounds(case, V):
    """Smallest and largest E allowed for V locations."""
    lo, hi = V - 1, min(3 * V, V * (V - 1) // 2)
    if case.signature:
        s = case.scenario
        if s == 1:    # average degree 2.2 to 3.2
            lo, hi = max(lo, -(-11 * V // 10)), min(hi, 16 * V // 10)
        elif s == 2:  # average degree 2.0 to 2.6
            lo, hi = max(lo, V), min(hi, 13 * V // 10)
        elif s == 4:  # average degree at least 3.5
            lo = max(lo, -(-7 * V // 4))
        elif s == 5:  # average degree at most 2.4
            hi = min(hi, 6 * V // 5)
    return lo, hi


def grid_graph(rng, V, lo, hi, degree_range, diagonals):
    """Locations sit on a grid and roads join neighbouring cells: a random
    spanning tree keeps the map connected, extra roads add alternatives.
    Small dense maps fall back to all pairs as candidate roads."""
    E = min(hi, max(lo, round(rng.uniform(*degree_range) * V / 2)))
    cols = max(1, round(V ** 0.5))
    candidates = []
    for i in range(V):
        r, c = divmod(i, cols)
        steps = [(0, 1), (1, 0)] + ([(1, 1), (1, -1)] if diagonals else [])
        for dr, dc in steps:
            if 0 <= c + dc < cols and (r + dr) * cols + c + dc < V:
                candidates.append((i, (r + dr) * cols + c + dc))
    if len(candidates) < E:
        candidates = [(u, v) for u in range(V) for v in range(u + 1, V)]
    rng.shuffle(candidates)
    parent = list(range(V))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    tree, rest = [], []
    for u, v in candidates:
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            tree.append((u, v))
        else:
            rest.append((u, v))
    return tree + rest[:E - (V - 1)]


def corridor(rng, V, max_edges):
    """Landslide corridor: 60% of the locations lie on one highway with the
    HQ (0) at its end; the others are villages hanging off it. A few short
    loops are added, and no location gets more than 4 roads."""
    h = max(3, -(-3 * V // 5))
    edges = {(i, i + 1) for i in range(h - 1)}
    degree = [0] * V
    for u, v in edges:
        degree[u] += 1
        degree[v] += 1
    for v in range(h, V):
        anchor = rng.randrange(1, v)
        while degree[anchor] >= 3:
            anchor = rng.randrange(1, v)
        edges.add((anchor, v))
        degree[anchor] += 1
        degree[v] += 1
    adj = [[] for _ in range(V)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    for _ in range(rng.randint(0, max_edges - (V - 1))):
        a = rng.randrange(1, V)
        if degree[a] >= 4:
            continue
        near = [b for b in nodes_within(adj, a, 3)
                if degree[b] < 4 and b != 0 and b not in adj[a] and b != a]
        if near:
            b = rng.choice(near)
            edges.add((min(a, b), max(a, b)))
            adj[a].append(b)
            adj[b].append(a)
            degree[a] += 1
            degree[b] += 1
    return sorted(edges)


def nodes_within(adj, src, depth):
    seen, frontier = {src}, [src]
    for _ in range(depth):
        frontier = [w for v in frontier for w in adj[v] if w not in seen]
        seen.update(frontier)
    return sorted(seen)


def relabel(rng, V, edges, hq):
    """Give location hq the id 0 (the HQ) and shuffle all other ids, so ids
    say nothing about the shape of the map."""
    others = [p for p in range(V) if p != hq]
    rng.shuffle(others)
    label = {hq: 0}
    for i, p in enumerate(others):
        label[p] = i + 1
    return sorted((min(label[u], label[v]), max(label[u], label[v])) for u, v in edges)


def make_roads(rng, edges, story):
    """Rows (u, v, minutes, cable); cable cost grows with the length of the road."""
    lo, hi = MINUTES[story]
    roads = []
    for u, v in edges:
        minutes = rng.randint(lo, hi)
        cable = min(100, max(1, round(minutes * rng.uniform(1.0, 1.6)) + rng.randint(0, 10)))
        roads.append((u, v, minutes, cable))
    return roads


def assign_types(case, rng, V):
    """Location 0 is the depot (HQ); the rest are shelters, hospitals and
    junctions, with at least 3 shelters or hospitals for the targets."""
    cyclone = case.signature and case.scenario == 3
    shelters = max(1, round(rng.uniform(*((0.30, 0.40) if cyclone else (0.15, 0.25))) * V))
    if cyclone:
        shelters = max(shelters, (V + 3) // 4)  # at least 25% of locations
    hospitals = max(1, round(rng.uniform(0.05, 0.10) * V))
    shelters = max(shelters, 3 - hospitals)
    ids = list(range(1, V))
    rng.shuffle(ids)
    types = ["J"] * V
    types[0] = "D"
    for i in ids[:shelters]:
        types[i] = "S"
    for i in ids[shelters:shelters + hospitals]:
        types[i] = "H"
    return types


def assign_penalties(case, rng, V):
    """Penalty 0 at the HQ. In the Delta Flood 45% to 60% of the locations
    are flooded (penalty 2 or more); elsewhere penalties are mostly low."""
    if case.signature and case.scenario == 1:
        flooded = min(V - 1, max(-(-4 * V // 10), round(rng.uniform(0.45, 0.60) * V)))
        wet = set(rng.sample(range(1, V), flooded))
        penalties = [rng.choice((2, 4, 6)) if i in wet else rng.choice((0, 1)) for i in range(V)]
    else:
        penalties = rng.choices(PENALTIES, PENALTY_WEIGHTS, k=V)
    penalties[0] = 0
    return penalties


def make_waves(case, rng, E, forced=None):
    """2 to 5 disjoint waves (3 to 5 where the story says so), each closing
    1 to max(1, floor(E / 4)) roads. forced must be closed by some wave."""
    count = rng.randint(3 if case.signature and case.scenario in (1, 3, 5) else 2, 5)
    largest = max(1, min(E // 4, E // (2 * count)))
    sizes = [rng.randint(1, largest) for _ in range(count)]
    chosen = rng.sample(range(E), sum(sizes))
    if forced is not None and forced not in chosen:
        chosen[0] = forced
    waves, start = [], 0
    for s in sizes:
        waves.append(sorted(chosen[start:start + s]))
        start += s
    return waves


def adjacency(V, roads):
    """adj[u] = list of (v, road_no, minutes)."""
    adj = [[] for _ in range(V)]
    for no, (u, v, minutes, _) in enumerate(roads):
        adj[u].append((v, no, minutes))
        adj[v].append((u, no, minutes))
    return adj


def bfs_hops(adj, src, closed=()):
    hops = [-1] * len(adj)
    hops[src] = 0
    queue = deque([src])
    while queue:
        u = queue.popleft()
        for v, no, _ in adj[u]:
            if hops[v] == -1 and no not in closed:
                hops[v] = hops[u] + 1
                queue.append(v)
    return hops


def dijkstra(adj, penalties, src):
    INF = float("inf")
    cost = [INF] * len(adj)
    cost[src] = 0
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > cost[u]:
            continue
        for v, _, minutes in adj[u]:
            nd = d + minutes + penalties[v]
            if nd < cost[v]:
                cost[v] = nd
                heapq.heappush(heap, (nd, v))
    return cost


def fewest_roads_cost(adj, penalties, src):
    """Cheapest cost among the routes that use the fewest roads: a DP over
    the BFS levels, where each step must go one level deeper."""
    hops = bfs_hops(adj, src)
    best = [float("inf")] * len(adj)
    best[src] = 0
    for u in sorted((v for v in range(len(adj)) if hops[v] >= 0), key=lambda v: hops[v]):
        for v, _, minutes in adj[u]:
            if hops[v] == hops[u] + 1:
                best[v] = min(best[v], best[u] + minutes + penalties[v])
    return best


def find_cut(rng, adj, targets):
    """A road on the route to some target whose closure cuts that target off."""
    for t in rng.sample(targets, len(targets)):
        hops = bfs_hops(adj, 0)
        path, v = [], t
        while v != 0:
            u, no = next((u, no) for u, no, _ in adj[v] if hops[u] == hops[v] - 1)
            path.append(no)
            v = u
        for no in rng.sample(path, len(path)):
            if bfs_hops(adj, 0, closed={no})[t] == -1:
                return no
    return None


def shortest_looks_cheapest_trap(case, rng):
    """Case 48: a levee backbone of 520 to 700 locations gives a longest
    distance of at least 519 roads; villages join one or two neighbouring
    backbone locations, so they never shorten it. Next to the HQ a hospital
    is reached by 3 slow, dangerous roads or by 9 fast, safe ones: every
    fewest-roads route costs at least 162 and the cheapest at most 18 plus
    the hospital penalty."""
    V = case.size("locations", rng)
    B = rng.randint(520, 700)
    a1, a2, hospital = B, B + 1, B + 2
    detour = list(range(B + 3, B + 11))
    minutes = {(i, i + 1): rng.randint(1, 60) for i in range(B - 1)}
    for u, v in [(0, a1), (a1, a2), (a2, hospital)]:
        minutes[(u, v)] = rng.randint(50, 60)
    chain = [0] + detour + [hospital]
    for u, v in zip(chain, chain[1:]):
        minutes[(min(u, v), max(u, v))] = rng.randint(1, 2)
    for v in range(B + 11, V):
        p = rng.randrange(1, B)
        minutes[(p, v)] = rng.randint(1, 60)
        if p + 1 < B and rng.random() < 0.4:
            minutes[(p + 1, v)] = rng.randint(1, 60)

    types = assign_types(case, rng, V)
    types[a1] = types[a2] = "J"
    types[hospital] = "H"
    types[B - 1] = "S"  # a shelter at the far end of the levee
    penalties = assign_penalties(case, rng, V)
    penalties[a1] = penalties[a2] = 6
    for v in detour:
        penalties[v] = 0
    others = [i for i in range(V) if types[i] in "SH" and i not in (hospital, B - 1)]
    if not others:
        return None
    special = [hospital, B - 1, rng.choice(others)]

    # Shuffle the ids (HQ stays 0) and carry the targets along.
    order = list(range(1, V))
    rng.shuffle(order)
    label = {0: 0}
    for i, p in enumerate(order):
        label[p] = i + 1
    new_types, new_pen = [None] * V, [0] * V
    for p in range(V):
        new_types[label[p]], new_pen[label[p]] = types[p], penalties[p]
    roads = []
    for (u, v), m in sorted(((min(label[u], label[v]), max(label[u], label[v])), m)
                            for (u, v), m in minutes.items()):
        roads.append((u, v, m, min(100, max(1, round(m * rng.uniform(1.0, 1.6)) + rng.randint(0, 10)))))
    targets = [label[t] for t in special]
    waves = make_waves(case, rng, len(roads))
    return new_types, new_pen, roads, targets, waves
