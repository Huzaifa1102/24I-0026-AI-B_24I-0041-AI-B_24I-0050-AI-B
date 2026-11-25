"""Checks of the hard planning data: sites and the planted tour, the sensor
graph and its cover, the safety rules and their assignment (V2, V3, V5, V6),
and variety rule 3 (V7)."""

import spec


def check(case, fail):
    check_tour(case, fail)
    check_sensors(case, fail)
    check_safety(case, fail)


def check_tour(case, fail):
    sites = case.sheets["sites"]
    n = len(sites)
    lo, hi = spec.size_range(case.no, "sites")
    if not lo <= n <= hi:
        fail("V2", f"sites: {n} sites, allowed {lo} to {hi}")
    if [s[0] for s in sites] != list(range(n)):
        fail("V3", "sites: site_no must run 0, 1, ..., n - 1")
    if any(not (0 <= x <= 999 and 0 <= y <= 999) for _, x, y in sites):
        fail("V2", "sites: a coordinate is outside 0 to 999")
    points = [(x, y) for _, x, y in sites]
    if len(set(points)) != n:
        fail("V3", "sites: two sites are equal")

    tour = case.sheets["tour"]
    if [t[0] for t in tour] != list(range(len(tour))):
        fail("V3", "tour: step must run 0, 1, ...")
    order = [t[1] for t in tour]
    if sorted(order) != list(range(n)) or not order or order[0] != 0:
        fail("V6", "tour: the planted tour must visit every site exactly once, starting at site 0")
        return
    length = closed_length(points, order)
    if case.row["tour_length"] != length:
        fail("V6", f"cases: tour_length {case.row['tour_length']}, but the planted tour is {length} long")
    if case.tier in ("L", "X") and length > closed_length(points, nearest_neighbour(points)):
        fail("V6", "tour: the planted tour is longer than the nearest-neighbour tour")
    if case.tier == "S" and case.claim("tour_opt") != shortest_tour(points):
        fail("V5", f"claims: tour_opt {case.claim('tour_opt')} but the shortest tour is {shortest_tour(points)}")


def manhattan(p, q):
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


def closed_length(points, order):
    return sum(manhattan(points[a], points[b]) for a, b in zip(order, order[1:] + order[:1]))


def nearest_neighbour(points):
    """From site 0 go to the nearest unvisited site, ties to the lower site_no."""
    order, left = [0], list(range(1, len(points)))
    while left:
        here = points[order[-1]]
        nxt = min(left, key=lambda j: (manhattan(here, points[j]), j))
        order.append(nxt)
        left.remove(nxt)
    return order


def shortest_tour(points):
    """Held-Karp dynamic programming over subsets (independent of the
    generator's search over all permutations)."""
    n = len(points)
    if n == 1:
        return 0
    full = 1 << (n - 1)
    INF = float("inf")
    dp = [[INF] * n for _ in range(full)]  # dp[set of sites 1..n-1][last site]
    for j in range(1, n):
        dp[1 << (j - 1)][j] = manhattan(points[0], points[j])
    for mask in range(full):
        for j in range(1, n):
            if dp[mask][j] == INF:
                continue
            for k in range(1, n):
                if not mask & (1 << (k - 1)):
                    nxt = mask | (1 << (k - 1))
                    dp[nxt][k] = min(dp[nxt][k], dp[mask][j] + manhattan(points[j], points[k]))
    return min(dp[full - 1][j] + manhattan(points[j], points[0]) for j in range(1, n))


def check_sensors(case, fail):
    n, k = case.row["sensor_nodes"], case.row["sensor_k"]
    lo, hi = spec.size_range(case.no, "sensors")
    if not lo <= n <= hi:
        fail("V2", f"cases: sensor_nodes {n}, allowed {lo} to {hi}")
    edges = case.sheets["sensor_edges"]
    for u, v in edges:
        if not 0 <= u < v < n:
            fail("V3", f"sensor_edges: edge {u}-{v} needs 0 <= u < v < sensor_nodes")
    if len(set(edges)) != len(edges):
        fail("V3", "sensor_edges: an edge is repeated")
    if len(edges) < n - 1:
        fail("V2", f"sensor_edges: {len(edges)} edges, at least n - 1 = {n - 1} are needed")

    cover = [c[0] for c in case.sheets["sensor_cover"]]
    if not 2 <= k <= n / 2:
        fail("V2", f"cases: sensor_k {k} must satisfy 2 <= k <= n / 2")
    if any(not 0 <= c < n for c in cover) or len(set(cover)) != len(cover):
        fail("V3", "sensor_cover: cover nodes must exist and be distinct")
    if len(cover) != k:
        fail("V6", f"sensor_cover: {len(cover)} nodes, but sensor_k is {k}")
    chosen = set(cover)
    missed = [(u, v) for u, v in edges if u not in chosen and v not in chosen]
    if missed:
        fail("V6", f"sensor_cover: edge {missed[0][0]}-{missed[0][1]} is not touched by the cover")
    if case.tier == "S" and case.claim("cover_min") != smallest_cover(edges):
        fail("V5", f"claims: cover_min {case.claim('cover_min')} but the smallest cover has {smallest_cover(edges)} nodes")


def smallest_cover(edges):
    """Every edge u-v needs u or v in the cover: branch on the two choices."""
    if not edges:
        return 0
    u, v = edges[0]
    return 1 + min(smallest_cover([e for e in edges if u not in e]),
                   smallest_cover([e for e in edges if v not in e]))


def check_safety(case, fail):
    m = case.row["safety_vars"]
    lo, hi = spec.size_range(case.no, "switches")
    if not lo <= m <= hi:
        fail("V2", f"cases: safety_vars {m}, allowed {lo} to {hi}")
    rules = case.sheets["safety_rules"]
    if [r[0] for r in rules] != list(range(len(rules))):
        fail("V3", "safety_rules: rule_no must run 0, 1, ...")
    for no, *lits in rules:
        if any(lit == 0 or abs(lit) > m for lit in lits):
            fail("V3", f"safety_rules: rule {no} refers to a switch that does not exist")
        elif len({abs(lit) for lit in lits}) != 3:
            fail("V2", f"safety_rules: rule {no} must use three different switches")
    if not 2 * m <= len(rules) <= 6 * m:
        fail("V2", f"safety_rules: {len(rules) / m:.2f} rules per switch, allowed 2.0 to 6.0")

    planted = case.sheets["safety_planted"]
    if [p[0] for p in planted] != list(range(1, m + 1)):
        fail("V3", "safety_planted: switch must run 1 to safety_vars")
    if any(value not in (0, 1) for _, value in planted):
        fail("V2", "safety_planted: a value is not 0 or 1")
    on = {switch: value for switch, value in planted}
    for no, *lits in rules:
        if not any(on.get(abs(lit)) == (1 if lit > 0 else 0) for lit in lits):
            fail("V6", f"safety_planted: rule {no} ({lits}) is not satisfied by the planted assignment")


def check_workbook(cases, fail):
    """Variety rule 3 over the 26 cases of tiers M and L."""
    ratios = [(len(c.sheets["safety_rules"]), c.row["safety_vars"]) for c in cases if c.tier in ("M", "L")]
    outside = sum(1 for r, m in ratios if not 5 * m <= 2 * r <= 12 * m)
    low = sum(1 for r, m in ratios if 2 * r < 7 * m)
    middle = sum(1 for r, m in ratios if 7 * m <= 2 * r and 5 * r <= 24 * m)
    high = sum(1 for r, m in ratios if 5 * r > 24 * m)
    if outside or low < 5 or middle < 8 or high < 5:
        fail("V7", f"variety rule 3: rules per switch below 3.5 in {low} cases, 3.5 to 4.8 in {middle}, "
                   f"above 4.8 in {high}, outside 2.5 to 6.0 in {outside} (need 5, 8, 5 and 0)")
