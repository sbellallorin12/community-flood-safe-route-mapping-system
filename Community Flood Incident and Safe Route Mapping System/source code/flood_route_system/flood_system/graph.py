"""Weighted, undirected adjacency-list graph."""
from dataclasses import dataclass
from math import isfinite
from datetime import datetime
from typing import Optional

PASSABLE = "Passable"
ALLOWED_STATUSES = (PASSABLE, "Flooded", "Temporarily Inaccessible")


@dataclass
class RoadEntry:
    neighbor: str
    distance: float
    status: str = PASSABLE
    report_time: Optional[str] = None


def clean_name(name):
    return " ".join(str(name).split())


class Graph:
    def __init__(self):
        self.adjacency = {}
        self._names = {}

    def resolve(self, name):
        return self._names.get(clean_name(name).casefold())

    def vertices(self):
        return list(self.adjacency)

    def vertex_count(self):
        return len(self.adjacency)

    def edge_count(self):
        return sum(len(v) for v in self.adjacency.values()) // 2

    def is_empty(self):
        return not self.adjacency

    def add_vertex(self, name):
        name = clean_name(name)
        if not name or self.resolve(name) is not None:
            return False
        self.adjacency[name] = []
        self._names[name.casefold()] = name
        return True

    def find_entry(self, a, b):
        a, b = self.resolve(a), self.resolve(b)
        if a is None or b is None:
            return None
        return next((e for e in self.adjacency[a] if e.neighbor == b), None)

    def add_edge(self, a, b, distance):
        a, b = self.resolve(a), self.resolve(b)
        try:
            distance = float(distance)
        except (TypeError, ValueError, OverflowError):
            return False
        if a is None or b is None or a == b or not isfinite(distance) or distance <= 0 or self.find_entry(a,b):
            return False
        self.adjacency[a].append(RoadEntry(b, distance))
        self.adjacency[b].append(RoadEntry(a, distance))
        return True

    def set_status(self, a, b, status, report_time=None):
        first, second = self.find_entry(a,b), self.find_entry(b,a)
        if first is None or second is None or status not in ALLOWED_STATUSES:
            return False
        when = report_time if report_time is not None else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        first.status = second.status = status
        first.report_time = second.report_time = when
        return True

    def edges(self):
        seen = set()
        for a, entries in self.adjacency.items():
            for e in entries:
                if e.neighbor not in seen:
                    yield a, e.neighbor, e
            seen.add(a)

    def check_invariants(self):
        if len(self._names) != len(self.adjacency):
            raise ValueError("Duplicate location names")
        for a, entries in self.adjacency.items():
            seen = set()
            for e in entries:
                if e.neighbor not in self.adjacency or e.neighbor == a or e.neighbor in seen:
                    raise ValueError("Invalid or duplicate endpoint")
                seen.add(e.neighbor)
                rev = self.find_entry(e.neighbor, a)
                if not rev or (rev.distance, rev.status, rev.report_time) != (e.distance, e.status, e.report_time):
                    raise ValueError("Asymmetric road")
                if not isfinite(e.distance) or e.distance <= 0 or e.status not in ALLOWED_STATUSES:
                    raise ValueError("Invalid road data")
                if e.status != PASSABLE and not e.report_time:
                    raise ValueError("Missing incident report time")
                if e.report_time:
                    datetime.fromisoformat(e.report_time)
        return True
