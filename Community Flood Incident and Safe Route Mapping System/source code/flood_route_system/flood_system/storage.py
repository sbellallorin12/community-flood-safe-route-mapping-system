"""Validated, atomic JSON persistence."""
import json
import os
from .graph import Graph, PASSABLE, ALLOWED_STATUSES

class StorageError(Exception):
    pass

def write_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
    os.replace(temp,path)

def save_graph(graph, path):
    graph.check_invariants()
    write_json(path, {"locations": graph.vertices(), "roads": [
        {"a":a,"b":b,"distance":e.distance,"status":e.status,"report_time":e.report_time}
        for a,b,e in graph.edges()]})

def load_graph(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        graph = Graph()
        for name in data["locations"]:
            if not isinstance(name,str) or not graph.add_vertex(name):
                raise ValueError("Invalid location")
        for r in data["roads"]:
            if not graph.add_edge(r["a"],r["b"],r["distance"]):
                raise ValueError("Invalid road")
            status, when = r.get("status",PASSABLE), r.get("report_time")
            if status not in ALLOWED_STATUSES or (status != PASSABLE and not when):
                raise ValueError("Invalid status/report time")
            if when is not None:
                graph.set_status(r["a"],r["b"],status,when)
            elif status != PASSABLE:
                raise ValueError("Invalid report time")
        graph.check_invariants()
        return graph
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise StorageError(f"Could not load network: {exc}") from exc
