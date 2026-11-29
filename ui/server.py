"""Web interface of the LIFELINE engine (bonus, Section 11).

    python -m ui.server            then open http://localhost:8021

A small JSON API over the same engine code the command line uses, plus one
web page (ui/index.html). Only the Python standard library is used.
"""

import json
import os
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from src import campaign, emergency, inventory, loader, routing, scheduling, validation

PORT = 8021
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
TABLES = ["crates", "locations", "roads", "waves", "windows", "incidents"]
CATEGORIES = ["Food", "Water", "Medicine", "Tool", "Rare"]
SCENARIOS = {1: "Delta Flood", 2: "Mountain Earthquake", 3: "Coastal Cyclone", 4: "Urban Flash Flood",
             5: "Landslide Corridor", 6: "Outbreak Camp"}
_cases, _index, _lock = {}, None, threading.Lock()


class UserError(Exception):
    """A problem the user can fix; shown as a message, not a crash."""


def index():
    global _index
    with _lock:
        if _index is None:
            _index = loader.case_index()
        return _index


def get_case(case_id):
    case_id = (case_id or "").strip()
    if not case_id:
        raise UserError("Type a case id, for example 21-48.")
    with _lock:
        if case_id in _cases:
            return _cases[case_id]
    if case_id not in {i["case_id"] for i in index()}:
        raise UserError(f"Case {case_id} is not in {loader.MASTER_VERSION}.")
    case = loader.load_cases([case_id], TABLES, index=index())[case_id]
    with _lock:
        _cases[case_id] = case
    return case


def number(params, name, default=None, low=None):
    text = params.get(name, [None])[0]
    if text in (None, ""):
        if default is None:
            raise UserError(f"{name} is missing.")
        return default
    try:
        value = int(text)
    except ValueError:
        raise UserError(f"{name} must be a whole number, not '{text}'.")
    if low is not None and value < low:
        raise UserError(f"{name} must be at least {low}.")
    return value


def timed(fn):
    start = time.perf_counter()
    result = fn()
    return result, round((time.perf_counter() - start) * 1000, 2)


def api_suggestions(params):
    ix = index()
    return {"default": [loader.sample(ix, t, 1)[0] for t in "SMLX"] + ["21-48"],
            "ours": [f"21-{k:02d}" for k in range(50)]}


def api_case(params):
    case = get_case(params.get("id", [""])[0])
    info = case.info
    waves = sorted({w for w, _ in case.table("waves")})
    return {"id": case.id, "tier": case.tier, "scenario": case.scenario, "scenario_name": SCENARIOS[case.scenario],
            "counts": {t: len(case.table(t)) for t in TABLES}, "capacity": info["capacity"],
            "targets": [info["target_0"], info["target_1"], info["target_2"]], "waves": len(waves),
            "validation": {m: p[:3] for m, p in validation.check_case(case).items()}}


def api_inventory(params):
    case = get_case(params.get("id", [""])[0])
    capacity = number(params, "capacity", case.info["capacity"], low=0)
    crates = [(c[0], c[2], c[3]) for c in case.table("crates")]
    validation.require(validation.check_crates(case.table("crates"), capacity))
    cells = len(crates) * (capacity + 1)
    if cells > 60_000_000:
        raise UserError(f"That capacity needs {cells:,} table cells; keep n x W below 60 million in the interface.")
    (best, chosen), ms_dp = timed(lambda: inventory.best_load(crates, capacity))
    (greedy, g_chosen), ms_g = timed(lambda: inventory.ratio_greedy(crates, capacity))
    weight = {c: w for c, w, _ in crates}
    picked, g_picked = set(chosen), set(g_chosen)
    by_cat = {name: {"dp_weight": 0, "dp_value": 0, "greedy_weight": 0, "greedy_value": 0, "all": 0}
              for name in CATEGORIES}
    for cid, cat, w, v, _, _ in case.table("crates"):
        slot = by_cat[CATEGORIES[cat]]
        slot["all"] += 1
        if cid in picked:
            slot["dp_weight"] += w
            slot["dp_value"] += v
        if cid in g_picked:
            slot["greedy_weight"] += w
            slot["greedy_value"] += v
    return {"capacity": capacity, "crates": len(crates), "by_category": by_cat,
            "dp": {"value": best, "count": len(chosen), "weight": sum(weight[c] for c in chosen), "ms": ms_dp},
            "greedy": {"value": greedy, "count": len(g_chosen), "weight": sum(weight[c] for c in g_chosen), "ms": ms_g},
            "rows": [{"id": c, "cat": r[1], "weight": r[2], "value": r[3], "dp": c in picked, "greedy": c in g_picked}
                     for r in case.table("crates")[:60] for c in [r[0]]]}


def closed_roads(case, rule):
    waves = {}
    for w, road in case.table("waves"):
        waves.setdefault(w, set()).add(road)
    if rule in ("", "none"):
        return set(), "no closures"
    if rule == "all":
        return set().union(*waves.values()) if waves else set(), "all waves closed"
    if rule.startswith("wave"):
        ids = sorted(waves)
        i = number({"wave": [rule[4:]]}, "wave", low=0)
        if not ids:
            return set(), "no waves in this case"
        return waves[ids[i % len(ids)]], f"wave {ids[i % len(ids)]} closed"
    raise UserError(f"Unknown closure rule '{rule}'.")


def api_route(params):
    case = get_case(params.get("id", [""])[0])
    V = len(case.table("locations"))
    target = number(params, "target", case.info["target_0"], low=0)
    if target >= V:
        raise UserError(f"Location {target} does not exist; this map has locations 0 to {V - 1}.")
    closed, label = closed_roads(case, params.get("closed", ["none"])[0])
    plan, ms = timed(lambda: routing.plan(case.table("locations"), case.table("roads"), 0, target, closed))
    kind = {i: t for i, t, _ in case.table("locations")}
    adj = routing.build_adjacency(V, case.table("roads"), closed)
    penalty = [p for _, _, p in case.table("locations")]

    def steps(route):
        return [next(m for w, m in adj[u] if w == v) + penalty[v] for u, v in zip(route, route[1:])]

    out = {"target": target, "closed": label, "closed_count": len(closed), "reachable": len(plan["reachable"]),
           "locations": V, "ms": ms, "cheapest": None, "fewest": None}
    if plan["cheapest"]:
        cost, route = plan["cheapest"]
        out["cheapest"] = {"cost": cost, "route": [[v, kind[v]] for v in route], "steps": steps(route)}
        roads, froute, fcost = plan["fewest"]
        out["fewest"] = {"cost": fcost, "roads": roads, "route": [[v, kind[v]] for v in froute], "steps": steps(froute)}
    return out


def api_windows(params):
    case = get_case(params.get("id", [""])[0])
    day = number(params, "day", 0, low=0)
    windows = [w for w in case.table("windows") if day == 0 or (w[0] + day) % 5 != 0]
    most, ms_c = timed(lambda: scheduling.most_windows(windows))
    (value, chosen), ms_v = timed(lambda: scheduling.best_value(windows))
    (base, b_chosen), ms_b = timed(lambda: scheduling.value_first(windows))
    picked, b_picked = set(chosen), set(b_chosen)
    # every staffed window (up to 60), filled up to 80 with the earliest others
    staffed = [w for w in windows if w[0] in picked][:60]
    others = [w for w in sorted(windows, key=lambda w: (w[1], w[0])) if w[0] not in picked][:80 - len(staffed)]
    show = sorted(staffed + others, key=lambda w: (w[1], w[0]))
    return {"available": len(windows), "most": len(most), "value": value, "staffed": len(chosen), "baseline": base,
            "ms": {"count": ms_c, "value": ms_v, "baseline": ms_b},
            "shown": [{"id": w[0], "start": w[1], "finish": w[2], "value": w[3], "dp": w[0] in picked,
                       "baseline": w[0] in b_picked} for w in show]}


def api_alarms(params):
    case = get_case(params.get("id", [""])[0])
    alarms = case.table("incidents")
    if not alarms:
        return {"alarms": 0, "message": "This case has no alarms."}
    order, ms_h = timed(lambda: emergency.release_heap(alarms))
    _, ms_l = timed(lambda: emergency.release_sorted_list(alarms))
    arrival = {a[0]: a for a in alarms}
    waits = [t - arrival[a][1] for t, a in order]
    series, i, step = [], 0, max(1, len(order) // 200)
    for k, (t, _) in enumerate(order):
        while i < len(alarms) and alarms[i][1] <= t:
            i += 1
        if k % step == 0:
            series.append([t, i - k - 1])
    return {"alarms": len(alarms), "mean_wait": round(sum(waits) / len(waits), 1), "max_wait": max(waits),
            "ms": {"heap": ms_h, "list": ms_l}, "queue": series,
            "first": [{"tick": t, "id": a, "priority": arrival[a][2], "arrived": arrival[a][1]} for t, a in order[:25]]}


def api_campaign(params):
    case = get_case(params.get("id", [""])[0])
    days, ms = timed(lambda: campaign.run_campaign(case))
    for d in days:
        d["checks"] = [[name, ok] for name, ok in d["checks"]]
        d.pop("route", None)
    return {"days": days, "totals": campaign.totals(days), "ms": ms}


ROUTES = {"/api/suggestions": api_suggestions, "/api/case": api_case, "/api/inventory": api_inventory,
          "/api/route": api_route, "/api/windows": api_windows, "/api/alarms": api_alarms,
          "/api/campaign": api_campaign}


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            with open(PAGE, "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        handler = ROUTES.get(url.path)
        if handler is None:
            return self.send(404, {"error": "Not found."})
        try:
            self.send(200, handler(parse_qs(url.query)))
        except UserError as exc:
            self.send(400, {"error": str(exc)})
        except validation.InvalidInput as exc:
            self.send(400, {"error": f"The case's data is not valid: {exc}"})
        except loader.DataError as exc:
            self.send(500, {"error": f"Dataset problem: {exc}"})
        except Exception as exc:  # never show a stack trace to the user
            self.send(500, {"error": f"Unexpected error: {type(exc).__name__}: {exc}"})

    def log_message(self, *args):
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://localhost:{PORT}"
    print(f"LIFELINE interface running at {url}  (Ctrl+C to stop)")
    if os.environ.get("LIFELINE_NO_BROWSER") is None:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopped")


if __name__ == "__main__":
    main()
