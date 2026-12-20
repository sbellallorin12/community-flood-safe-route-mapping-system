from .graph import ALLOWED_STATUSES
from .validation_notification import OperationResult, MSG_ACCESS_DENIED

def update_road_status(graph, authorized, a, b, status):
    if not authorized:
        return OperationResult(False, MSG_ACCESS_DENIED)
    a, b = graph.resolve(a), graph.resolve(b)
    if a is None or b is None:
        return OperationResult(False, "Location not found")
    if not graph.find_entry(a,b):
        return OperationResult(False, "Road connection not found")
    if status not in ALLOWED_STATUSES:
        return OperationResult(False, "Invalid status")
    graph.set_status(a,b,status)
    e = graph.find_entry(a,b)
    return OperationResult(True, "Road status updated", (a,b,status,e.report_time))
