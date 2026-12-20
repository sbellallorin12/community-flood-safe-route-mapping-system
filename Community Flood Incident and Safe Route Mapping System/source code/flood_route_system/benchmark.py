"""Measures route-search time. Run:  python benchmark.py"""
import itertools, platform, random, statistics, time
from flood_system.graph import Graph
from flood_system.road_connection import connect_locations
from flood_system.road_status import update_road_status
from flood_system.route_finding import find_route
from flood_system.sample_data import build_sample_graph


def timed_searches(g, pairs, rounds):
    times = []
    for _ in range(rounds):
        for s, t in pairs:
            t0 = time.perf_counter(); find_route(g, s, t); times.append(time.perf_counter() - t0)
    return times


def synthetic(n, seed=1):
    """Synthetic connected graph (NOT sample data): a chain plus random extra roads, ~2n roads."""
    rng = random.Random(seed); g = Graph()
    names = [f"N{i}" for i in range(n)]
    for x in names: g.add_vertex(x)
    for i in range(1, n): g.add_edge(names[i-1], names[i], rng.uniform(0.1, 1.0))
    while g.edge_count() < 2 * n:
        a, b = rng.sample(names, 2)
        if g.find_entry(a, b) is None: g.add_edge(a, b, rng.uniform(0.1, 1.0))
    return g, names


if __name__ == "__main__":
    print(f"Python {platform.python_version()} on {platform.system()} {platform.machine()}")
    g = build_sample_graph()
    pairs = list(itertools.permutations(g.vertices(), 2))
    print(f"\n1) SAMPLE NETWORK ({g.vertex_count()} locations, {g.edge_count()} roads), all Passable")
    for label, setup in (("all roads Passable", lambda: None),
                         ("after 5 roads flooded", lambda: [update_road_status(g, True, a, b, "Flooded") for a, b in
                          [("Main Street Corner", "Boulevard Junction"), ("Market Junction", "Park Junction"),
                           ("Church Junction", "Parish Church"), ("Fire Station", "Bridge Approach"),
                           ("Riverside Corner", "Park Junction")]])):
        setup()
        t = timed_searches(g, pairs, 20)
        print(f"   {label}: {len(t)} searches | mean {statistics.mean(t)*1000:.3f} ms | "
              f"max {max(t)*1000:.3f} ms | target < 2000 ms -> {'MET' if max(t) < 2 else 'NOT MET'}")
    print("\n2) SCALING (synthetic graphs, only to show growth; ~2V roads, 20 searches each)")
    print("      V      mean ms      max ms")
    for n in (20, 100, 200, 400, 800):
        sg, names = synthetic(n); rng = random.Random(3)
        prs = [tuple(rng.sample(names, 2)) for _ in range(20)]
        t = timed_searches(sg, prs, 1)
        print(f"   {n:>4}   {statistics.mean(t)*1000:>9.3f}   {max(t)*1000:>9.3f}")
