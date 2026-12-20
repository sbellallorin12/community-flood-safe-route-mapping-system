"""Imaginary academic data with illustrative Manila-area coordinates.

These nodes and direct connections do not represent surveyed roads/facilities.
"""
from .graph import Graph

POSITIONS = {
    "Barangay Hall": [14.5984,120.9786],
    "Main Street Corner": [14.5967,120.9831],
    "Boulevard Junction": [14.5791,120.9822],
    "Market Junction": [14.6030,120.9765],
    "Park Junction": [14.5845,120.9909],
    "Church Junction": [14.5998,120.9849],
    "Parish Church": [14.6015,120.9876],
    "Fire Station": [14.5947,120.9907],
    "Bridge Approach": [14.5962,120.9948],
    "Riverside Corner": [14.5915,120.9883],
    "Sample General Hospital": [14.5721,120.9960],
    "Intramuros": [14.5916,120.9737],
    "Ermita": [14.5824,120.9784],
    "Malate": [14.5689,120.9852],
    "Roxas Blvd": [14.5710,120.9804],
    "Binondo": [14.6035,120.9748],
    "Sampaloc": [14.6072,120.9970],
    "Evacuation Center": [14.5797,120.9992],
}

ROADS = [
    ("Barangay Hall","Main Street Corner",0.55),
    ("Barangay Hall","Intramuros",0.95),
    ("Barangay Hall","Market Junction",0.65),
    ("Market Junction","Binondo",0.35),
    ("Market Junction","Church Junction",0.90),
    ("Church Junction","Parish Church",0.40),
    ("Church Junction","Main Street Corner",0.45),
    ("Parish Church","Sampaloc",1.25),
    ("Main Street Corner","Boulevard Junction",2.20),
    ("Main Street Corner","Riverside Corner",0.90),
    ("Riverside Corner","Fire Station",0.50),
    ("Fire Station","Bridge Approach",0.50),
    ("Bridge Approach","Sampaloc",1.40),
    ("Riverside Corner","Park Junction",0.90),
    ("Market Junction","Park Junction",2.90),
    ("Park Junction","Boulevard Junction",1.20),
    ("Park Junction","Evacuation Center",1.30),
    ("Boulevard Junction","Sample General Hospital",1.70),
    ("Intramuros","Ermita",1.35),
    ("Ermita","Roxas Blvd",1.35),
    ("Roxas Blvd","Malate",0.75),
    ("Malate","Sample General Hospital",1.95),
    ("Evacuation Center","Sample General Hospital",0.95),
]

INCIDENTS = [
    ("Main Street Corner","Boulevard Junction","Flooded"),
    ("Market Junction","Park Junction","Flooded"),
    ("Fire Station","Bridge Approach","Temporarily Inaccessible"),
    ("Riverside Corner","Park Junction","Temporarily Inaccessible"),
    ("Church Junction","Parish Church","Flooded"),
]

def build_sample_graph():
    g = Graph()
    for name in POSITIONS:
        g.add_vertex(name)
    for a,b,distance in ROADS:
        g.add_edge(a,b,distance)
    return g

def apply_demo_incidents(g):
    for a,b,status in INCIDENTS:
        g.set_status(a,b,status)

def build_report_example_graph():
    g = Graph()
    for name in ("A","B","C","D","E"):
        g.add_vertex(name)
    for a,b,d in (("A","B",1),("B","C",1),("B","D",2),("D","E",1),("E","C",1),("A","D",4)):
        g.add_edge(a,b,d)
    return g
