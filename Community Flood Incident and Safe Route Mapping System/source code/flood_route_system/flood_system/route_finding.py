"""Dijkstra with minimum-distance scanning and edge filtering (no priority queue)."""
from dataclasses import dataclass, field
from .graph import PASSABLE

@dataclass
class RouteResult:
    ok: bool
    kind: str
    message: str
    path: list = field(default_factory=list)
    total_km: float = 0.0
    segments: list = field(default_factory=list)
    trace: list = field(default_factory=list)

def find_route(graph, start, end, trace=False):
    start, end = graph.resolve(start), graph.resolve(end)
    if start is None or end is None:
        return RouteResult(False, "INVALID", "Invalid location")
    if start == end:
        return RouteResult(False, "SAME", "You are already at the destination")
    unvisited = graph.vertices()
    dist = {v: float("inf") for v in unvisited}
    previous = {v: None for v in unvisited}
    dist[start] = 0.0
    steps = []
    while unvisited:
        current = min(unvisited, key=dist.get)
        if dist[current] == float("inf"):
            break
        unvisited.remove(current)
        step = {"selected": current, "distance": dist[current], "changes": [], "skipped": []}
        if trace:
            steps.append(step)
        if current == end:
            break
        for e in graph.adjacency[current]:
            if e.status != PASSABLE:
                if trace:
                    step["skipped"].append(f"{current} -> {e.neighbor} ({e.status})")
                continue
            candidate = dist[current] + e.distance
            if candidate < dist[e.neighbor]:
                dist[e.neighbor] = candidate
                previous[e.neighbor] = current
                if trace:
                    step["changes"].append(f"{e.neighbor}: {candidate:.2f} via {current}")
    if dist[end] == float("inf"):
        return RouteResult(False, "NO_ROUTE", "No available route found", trace=steps)
    path = [end]
    while path[-1] != start:
        path.append(previous[path[-1]])
    path.reverse()
    segments = [(a,b,graph.find_entry(a,b)) for a,b in zip(path,path[1:])]
    return RouteResult(True, "FOUND", "Route found", path, dist[end], segments, steps)
