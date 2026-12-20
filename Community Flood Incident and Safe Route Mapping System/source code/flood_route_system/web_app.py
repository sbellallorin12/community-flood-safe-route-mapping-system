"""
web_app.py - browser version of the Flood Route System.

Run:   python web_app.py [--load-sample] [--port 8000] [--data-dir DIR]
Open:  http://127.0.0.1:8000

Uses ONLY the Python standard library and re-uses the existing modules in
flood_system/ (same graph, same validation, same Dijkstra, same JSON files and
PIN hash as the command-line menu), so both versions always agree.
"""
import argparse
import json
import mimetypes
import math
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from flood_system import auth
from flood_system.graph import Graph, ALLOWED_STATUSES
from flood_system.location_management import add_location
from flood_system.road_connection import connect_locations
from flood_system.road_status import update_road_status
from flood_system.route_finding import find_route
from flood_system.storage import save_graph, load_graph, StorageError, write_json
from flood_system.validation_notification import (MSG_ACCESS_DENIED, ROUTE_REMINDER,
                                                  format_time)

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(ROOT, "web")
LOCK = threading.Lock()          # one request changes the graph at a time


class State:
    def __init__(self, data_dir):
        self.graph_path = os.path.join(data_dir, "network.json")
        self.auth_path = os.path.join(data_dir, "auth.json")
        self.map_path = os.path.join(data_dir, "map_positions.json")
        self.positions = {}
        self.graph = Graph()

    def load(self):
        if os.path.isfile(self.graph_path):
            self.graph = load_graph(self.graph_path)      # may raise StorageError
        if os.path.isfile(self.map_path):
            try:
                with open(self.map_path, encoding="utf-8") as f:
                    data = json.load(f)
                for name, value in data.items():
                    if name in self.graph.vertices() and isinstance(value, list) and len(value) == 2:
                        point = valid_position(*value)
                        if point:
                            self.positions[name] = point
            except (OSError, ValueError, TypeError, AttributeError) as exc:
                raise StorageError(f"Could not load map positions: {exc}") from exc

    def save(self):
        save_graph(self.graph, self.graph_path)
        write_json(self.map_path, self.positions)

    def network(self):
        g = self.graph
        return {
            "locations": g.vertices(),
            "positions": self.positions,
            "roads": [{"a": a, "b": b, "distance": e.distance, "status": e.status,
                       "report_time": e.report_time} for a, b, e in g.edges()],
            "statuses": list(ALLOWED_STATUSES),
            "pin_configured": auth.is_configured(self.auth_path),
            "min_pin_length": auth.MIN_PIN_LENGTH,
        }


def valid_position(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
        if math.isfinite(lat) and math.isfinite(lon) and -85 <= lat <= 85 and -180 <= lon <= 180:
            return [lat, lon]
    except (TypeError, ValueError, OverflowError):
        pass
    return None


STATE = None


def op_response(result, extra=None):
    body = {"ok": result.ok, "message": result.message}
    if extra:
        body.update(extra)
    return (200 if result.ok else 400), body


def authorized(payload):
    return auth.verify_pin(STATE.auth_path, str(payload.get("pin", "")))


def handle_api(path, payload):
    """Returns (http_status, dict)."""
    s = STATE
    if path == "/api/set-pin":
        new = str(payload.get("new_pin", ""))
        if auth.is_configured(s.auth_path) and not authorized(payload):
            return 403, {"ok": False, "message": MSG_ACCESS_DENIED}
        if not auth.set_pin(s.auth_path, new):
            return 400, {"ok": False,
                         "message": f"PIN must be at least {auth.MIN_PIN_LENGTH} characters."}
        return 200, {"ok": True, "message": "Authorization PIN saved."}

    if path == "/api/route":                       # read-only, no PIN needed
        r = find_route(s.graph, str(payload.get("start", "")), str(payload.get("end", "")))
        if r.ok:
            return 200, {"ok": True, "kind": r.kind, "message": r.message, "path": r.path,
                         "total_km": r.total_km, "reminder": ROUTE_REMINDER,
                         "segments": [{"a": a, "b": b, "distance": e.distance,
                                       "status": e.status,
                                       "report_time": format_time(e.report_time)}
                                      for a, b, e in r.segments]}
        # NO_ROUTE / SAME / INVALID are normal outcomes, not server errors
        return 200, {"ok": False, "kind": r.kind, "message": r.message}

    # everything below changes the network -> PIN first (as in the CLI)
    if not auth.is_configured(s.auth_path):
        return 400, {"ok": False, "message": "No authorization PIN is set yet."}
    if not authorized(payload):
        return 403, {"ok": False, "message": MSG_ACCESS_DENIED + " - no changes were made."}

    if path == "/api/location":
        lat, lon = payload.get("lat", ""), payload.get("lon", "")
        position = None
        if lat != "" or lon != "":
            position = valid_position(lat, lon)
            if position is None:
                return 400, {"ok": False, "message": "Enter both valid latitude and longitude, or leave both blank."}
        res = add_location(s.graph, str(payload.get("name", "")), authorized=True)
        if res.ok and position:
            s.positions[s.graph.vertices()[-1]] = position
    elif path == "/api/road":
        res = connect_locations(s.graph, str(payload.get("a", "")), str(payload.get("b", "")),
                                str(payload.get("distance", "")), authorized=True)
    elif path == "/api/status":
        res = update_road_status(s.graph, True, str(payload.get("a", "")),
                                 str(payload.get("b", "")), str(payload.get("status", "")))
        if res.ok:
            a, b, st, when = res.data
            res.message = f"{res.message}: {a} <-> {b} is now '{st}' (report time: {when})"
    else:
        return 404, {"ok": False, "message": "Unknown action."}
    if res.ok:
        try:
            s.save()
        except OSError as exc:
            return 500, {"ok": False, "message": f"Changed, but could not save to disk: {exc}"}
    return op_response(res, {"network": s.network()} if res.ok else None)


class Handler(BaseHTTPRequestHandler):
    server_version = "FloodRoute/2.0"

    def log_message(self, fmt, *args):
        print("  %s %s" % (self.command, self.path))

    def send_json(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/network":
            with LOCK:
                return self.send_json(200, STATE.network())
        if path == "/":
            path = "/index.html"
        full = os.path.normpath(os.path.join(WEB_DIR, path.lstrip("/")))
        if not full.startswith(WEB_DIR + os.sep) or not os.path.isfile(full):
            return self.send_json(404, {"ok": False, "message": "Not found"})
        with open(full, "rb") as f:
            data = f.read()
        self.send_response(200)
        mime = "image/webp" if full.endswith(".webp") else mimetypes.guess_type(full)[0] or "text/plain"
        self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 100_000:
                return self.send_json(413, {"ok": False, "message": "Request too large"})
            payload = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(payload, dict):
                raise ValueError
        except (ValueError, TypeError):
            return self.send_json(400, {"ok": False, "message": "Bad request"})
        with LOCK:
            try:
                status, body = handle_api(self.path.split("?", 1)[0], payload)
            except Exception as exc:                      # never crash the server
                status, body = 500, {"ok": False, "message": f"Server error: {exc}"}
        self.send_json(status, body)


def main():
    global STATE
    p = argparse.ArgumentParser(description="Flood Route System - web version")
    p.add_argument("--load-sample", action="store_true", help="replace saved network with the sample")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--data-dir", default=os.path.join(ROOT, "data"))
    args = p.parse_args()

    STATE = State(args.data_dir)
    try:
        STATE.load()
    except StorageError as exc:
        print(f"[ERROR] {exc}\nFix or delete {STATE.graph_path} and restart.")
        return
    if args.load_sample:
        from flood_system.sample_data import build_sample_graph, POSITIONS, apply_demo_incidents
        STATE.graph = build_sample_graph()
        STATE.positions = dict(POSITIONS)
        apply_demo_incidents(STATE.graph)
        STATE.save()
        print("Sample network loaded (ILLUSTRATIVE data).")
    elif STATE.graph.is_empty():
        print("Network is empty. Tip: run with --load-sample to try the demo data.")

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)   # this computer only
    print(f"Flood Route System running at  http://127.0.0.1:{args.port}   (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
