"""Sensors module: a sensor graph with a planted cover of sensor_k nodes that
touches every edge. On tier S also the exhaustive-search claim cover_min."""

from itertools import combinations


def generate(case):
    rng = case.rng("sensors")
    n = case.size("sensors", rng)
    k = rng.randint(max(2, n // 4), n // 2)
    cover = sorted(rng.sample(range(n), k))
    inside = set(cover)

    # Every edge gets at least one end in the cover, so the cover is valid by
    # construction. Each node outside the cover is watched by one cover node.
    edges = set()
    for v in range(n):
        if v not in inside:
            c = rng.choice(cover)
            edges.add((min(c, v), max(c, v)))
    most = k * (n - k) + k * (k - 1) // 2
    target = min(most, max(n - 1, round(n * rng.uniform(1.2, 2.0))))
    while len(edges) < target:
        c, v = rng.choice(cover), rng.randrange(n)
        if c != v:
            edges.add((min(c, v), max(c, v)))

    result = {
        "sheets": {
            "sensor_edges": sorted(edges),
            "sensor_cover": [(v,) for v in cover],
        },
        "fields": {"sensor_nodes": n, "sensor_k": k},
    }
    if case.tier == "S":
        result["claims"] = {"cover_min": smallest_cover(n, edges)}
    return result


def smallest_cover(n, edges):
    """Exhaustive search: try every node set, smallest sizes first."""
    for size in range(n + 1):
        for nodes in combinations(range(n), size):
            chosen = set(nodes)
            if all(u in chosen or v in chosen for u, v in edges):
                return size
