"""Driving instructions for an ordered set of graph waypoints, using OSRM."""
import json
import math
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen
from functools import lru_cache

SAMPLE = json.loads(Path(__file__).with_name("manila_route.json").read_text(encoding="utf-8"))
GATE = threading.Lock()
last_request = 0.0


def compact(data, count):
    if data.get("code") != "Ok" or not data.get("routes"):
        raise ValueError("No driving route")
    route = data["routes"][0]
    coords = route["geometry"]["coordinates"]
    if len(coords) < 2 or len(route["legs"]) != count - 1:
        raise ValueError("Incomplete route")
    steps = []
    for i, leg in enumerate(route["legs"]):
        for step in leg["steps"]:
            m = step["maneuver"]
            steps.append(dict(leg=i, name=step.get("name") or step.get("ref") or "",
                              distance=step["distance"], type=m["type"], modifier=m.get("modifier",""),
                              exit=m.get("exit"), location=m["location"], bearing=m.get("bearing_after",0)))
    if not steps:
        raise ValueError("No directions")
    return dict(distance=route["distance"], duration=route["duration"], coordinates=coords,
                steps=steps, stops=[w["location"] for w in data["waypoints"]])


@lru_cache(maxsize=40)
def online(points):
    global last_request
    coords = ";".join(f"{lon},{lat}" for lat,lon in points)
    url = "https://router.project-osrm.org/route/v1/driving/" + coords + "?overview=full&geometries=geojson&steps=true"
    with GATE:
        time.sleep(max(0,1.1-(time.monotonic()-last_request)))
        last_request = time.monotonic()
        req = Request(url, headers={"User-Agent":"CommunityFloodRouteAcademicDemo/3.0"})
        with urlopen(req,timeout=12) as response:
            data = json.load(response)
    return compact(data,len(points))


def directions(points, preview=False):
    if any(p is None for p in points):
        return {"ok":False,"message":"A waypoint has no coordinates. Street directions are unavailable."}
    if len(points)<2 or len(points)>80 or any(not all(math.isfinite(v) for v in p) for p in points):
        return {"ok":False,"message":"Choose a route with 2 to 80 mapped stops."}
    if points==SAMPLE["points"]:
        return {"ok":True, "drive":SAMPLE["drive"], "saved":True}
    if preview:
        return {"ok":False,"message":"Select Find Available Route to request driving directions."}
    try:
        return {"ok":True, "drive":online(tuple(map(tuple,points))), "saved":False}
    except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError):
        return {"ok":False,"message":"Street directions unavailable. Check your connection or try another route."}
