"""Tour module: relief sites as points and a planted closed tour through all
of them, starting at site 0. On tier S also the exhaustive-search claim
tour_opt (shortest closed tour, Manhattan distance)."""

from itertools import permutations


def generate(case):
    rng = case.rng("tour")
    n = case.size("sites", rng)
    points = []
    taken = set()
    while len(points) < n:  # no two sites equal
        p = (rng.randint(0, 999), rng.randint(0, 999))
        if p not in taken:
            taken.add(p)
            points.append(p)

    # The planted tour is the nearest-neighbour tour improved by 2-opt, so on
    # tiers L and X it is never longer than the nearest-neighbour tour.
    order = two_opt(points, nearest_neighbour(points), max_passes=None if n <= 50 else 3)
    result = {
        "sheets": {
            "sites": [(i, x, y) for i, (x, y) in enumerate(points)],
            "tour": list(enumerate(order)),
        },
        "fields": {"tour_length": tour_length(points, order)},
    }
    if case.tier == "S":
        result["claims"] = {"tour_opt": shortest_tour(points)}
    return result


def dist(p, q):
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


def tour_length(points, order):
    return sum(dist(points[order[i]], points[order[i - 1]]) for i in range(len(order)))


def nearest_neighbour(points):
    """From site 0, always go to the nearest unvisited site (ties: lower site_no)."""
    unvisited = set(range(1, len(points)))
    order = [0]
    while unvisited:
        last = points[order[-1]]
        nxt = min(unvisited, key=lambda j: (dist(last, points[j]), j))
        order.append(nxt)
        unvisited.remove(nxt)
    return order


def two_opt(points, order, max_passes=None):
    """Reverse a segment whenever that shortens the tour. Site 0 stays first."""
    order = order[:]
    n = len(order)
    passes = 0
    improved = True
    while improved and (max_passes is None or passes < max_passes):
        improved = False
        passes += 1
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                a, b = points[order[i - 1]], points[order[i]]
                c, d = points[order[j]], points[order[(j + 1) % n]]
                if dist(a, c) + dist(b, d) < dist(a, b) + dist(c, d):
                    order[i:j + 1] = reversed(order[i:j + 1])
                    improved = True
    return order


def shortest_tour(points):
    """Exhaustive search: every order of sites 1..n-1 after site 0."""
    best = None
    for rest in permutations(range(1, len(points))):
        length = tour_length(points, (0,) + rest)
        if best is None or length < best:
            best = length
    return best
