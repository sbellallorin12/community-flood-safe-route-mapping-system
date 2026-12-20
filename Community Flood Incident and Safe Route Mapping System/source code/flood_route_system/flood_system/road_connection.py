from math import isfinite
from .validation_notification import OperationResult, MSG_ACCESS_DENIED

def connect_locations(graph, a, b, distance, authorized=False):
    if not authorized:
        return OperationResult(False, MSG_ACCESS_DENIED)
    a, b = graph.resolve(a), graph.resolve(b)
    if a is None or b is None:
        return OperationResult(False, "Location not found")
    if a == b:
        return OperationResult(False, "Invalid road connection")
    if graph.find_entry(a,b):
        return OperationResult(False, "Road already exists")
    try:
        distance = float(distance)
    except (ValueError, TypeError, OverflowError):
        return OperationResult(False, "Invalid distance")
    if not isfinite(distance) or distance <= 0:
        return OperationResult(False, "Invalid distance")
    graph.add_edge(a,b,distance)
    return OperationResult(True, "Road connected", (a,b,distance))
