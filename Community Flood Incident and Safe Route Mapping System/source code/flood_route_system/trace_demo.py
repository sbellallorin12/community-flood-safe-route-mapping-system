"""Prints Dijkstra step by step - useful for explaining the algorithm to the professor."""
from flood_system.road_status import update_road_status
from flood_system.route_finding import find_route
from flood_system.sample_data import build_report_example_graph, build_sample_graph


def show_trace(g, s, t):
    r = find_route(g, s, t, trace=True)
    print(f"FIND_ROUTE({s}, {t})")
    for i, st in enumerate(r.trace, 1):
        print(f" Pass {i}: select {st['selected']} (dist {st['distance']:.2f})")
        for c in st["changes"]: print(f"          update: {c}")
        for k in st["skipped"]: print(f"          skipped (not Passable): {k}")
    print(f" Result: {r.message if not r.ok else ' -> '.join(r.path) + f'  ({r.total_km:.2f} km)'}\n")


if __name__ == "__main__":
    print("=== Report example (Figure 3.3 / Table 3.10), B-C flooded ===")
    g = build_report_example_graph(); update_road_status(g, True, "B", "C", "Flooded")
    show_trace(g, "B", "C")
    print("=== Sample network, Boulevard Junction - Sample General Hospital flooded ===")
    g = build_sample_graph(); update_road_status(g, True, "Boulevard Junction", "Sample General Hospital", "Flooded")
    show_trace(g, "Barangay Hall", "Sample General Hospital")
