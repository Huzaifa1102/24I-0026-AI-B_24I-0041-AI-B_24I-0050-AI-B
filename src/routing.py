"""Module B, route planning on today's map.

The travel cost of the directed step u -> v is minutes(u, v) + penalty(v);
roads closed today are left out. plan() gives a cheapest route and its cost
(or no route), the set of reachable locations, and the fewest-roads route,
found level by level visiting neighbours in ascending id.
"""

from collections import Counter

from .heap import BinaryHeap


def build_adjacency(V, roads, closed=(), ops=None):
    """adj[u] = [(v, minutes), ...] in ascending v, skipping closed roads.
    roads are (road_no, u, v, minutes, cable). The ascending order comes from
    one pass over the locations (a counting sort), O(V + E)."""
    ops = ops if ops is not None else Counter()
    closed = set(closed)
    incoming = [[] for _ in range(V)]
    for road_no, u, v, minutes, _ in roads:
        if road_no not in closed:
            incoming[v].append((u, minutes))
            incoming[u].append((v, minutes))
    adj = [[] for _ in range(V)]
    for neighbour in range(V):
        for owner, minutes in incoming[neighbour]:
            adj[owner].append((neighbour, minutes))
    return adj


def fewest_roads(adj, source, ops=None):
    """Breadth-first search: parent[] of the fewest-roads routes from source
    (-1 for the source, None if unreachable). Iterative, so long maps such as
    trap 48 cannot overflow a call stack."""
    ops = ops if ops is not None else Counter()
    parent = [None] * len(adj)
    parent[source] = -1
    queue, head = [source], 0
    ops["queue_ops"] += 1
    while head < len(queue):
        u = queue[head]
        head += 1
        ops["nodes_visited"] += 1
        for v, _ in adj[u]:
            ops["edges_examined"] += 1
            if parent[v] is None:
                parent[v] = u
                queue.append(v)
                ops["queue_ops"] += 1
    return parent


def cheapest_costs(adj, penalties, source, ops=None):
    """Dijkstra with a binary heap, O((V + E) log V). All step costs are
    positive, so the first time a location leaves the heap its cost is final.
    Stale heap entries are skipped instead of decreasing keys."""
    ops = ops if ops is not None else Counter()
    INF = float("inf")
    cost = [INF] * len(adj)
    parent = [None] * len(adj)
    cost[source], parent[source] = 0, -1
    done = [False] * len(adj)
    heap = BinaryHeap(ops)
    heap.push((0, source), source)
    ops["queue_ops"] += 1
    while len(heap):
        (d, _), u = heap.pop()
        ops["queue_ops"] += 1
        if done[u]:
            continue
        done[u] = True
        ops["nodes_visited"] += 1
        for v, minutes in adj[u]:
            ops["edges_examined"] += 1
            if done[v]:
                continue
            ops["relaxations"] += 1
            nd = d + minutes + penalties[v]
            if nd < cost[v]:
                cost[v], parent[v] = nd, u
                heap.push((nd, v), v)
                ops["queue_ops"] += 1
    return cost, parent


def route_to(parent, target):
    """The route source -> target from a parent array, or None."""
    if parent[target] is None:
        return None
    route = [target]
    while parent[route[-1]] != -1:
        route.append(parent[route[-1]])
    route.reverse()
    return route


def route_cost(route, adj, penalties):
    """Cost of driving a route on today's map."""
    total = 0
    for u, v in zip(route, route[1:]):
        total += next(m for w, m in adj[u] if w == v) + penalties[v]
    return total


def plan(locations, roads, source, target, closed=(), ops=None):
    """Everything Module B decides for one trip. locations are (loc_id, type,
    penalty), roads (road_no, u, v, minutes, cable). Returns a dict with:
      reachable   sorted ids reachable from source today
      cheapest    (cost, route) of a cheapest route, or None if unreachable
      fewest      (roads, route, cost) of the fewest-roads route, or None
    The fewest-roads route driven as is, is the baseline of Module B."""
    ops = ops if ops is not None else Counter()
    penalties = [p for _, _, p in locations]
    adj = build_adjacency(len(locations), roads, closed, ops)
    parent_bfs = fewest_roads(adj, source, ops)
    reachable = [v for v in range(len(adj)) if parent_bfs[v] is not None]
    if parent_bfs[target] is None:
        return {"reachable": reachable, "cheapest": None, "fewest": None}
    cost, parent = cheapest_costs(adj, penalties, source, ops)
    fewest = route_to(parent_bfs, target)
    return {
        "reachable": reachable,
        "cheapest": (cost[target], route_to(parent, target)),
        "fewest": (len(fewest) - 1, fewest, route_cost(fewest, adj, penalties)),
    }
