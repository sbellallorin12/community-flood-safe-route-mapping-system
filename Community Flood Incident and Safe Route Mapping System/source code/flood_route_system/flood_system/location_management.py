from .graph import clean_name
from .validation_notification import OperationResult, MSG_ACCESS_DENIED

def add_location(graph, name, authorized=False):
    if not authorized:
        return OperationResult(False, MSG_ACCESS_DENIED)
    name = clean_name(name)
    if not name:
        return OperationResult(False, "Invalid location name")
    if graph.resolve(name) is not None:
        return OperationResult(False, "Location already exists")
    graph.add_vertex(name)
    return OperationResult(True, "Location added", name)
