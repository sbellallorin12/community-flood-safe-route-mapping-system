"""Terminal menu sharing the web dashboard's graph and persistence."""
import os
from getpass import getpass
from . import auth
from .graph import Graph, ALLOWED_STATUSES
from .location_management import add_location
from .road_connection import connect_locations
from .road_status import update_road_status
from .route_finding import find_route
from .sample_data import build_sample_graph, POSITIONS
from .storage import load_graph, save_graph, StorageError, write_json
from .validation_notification import ROUTE_REMINDER, format_time

class FloodRouteApp:
    def __init__(self,data_dir):
        self.graph_path = os.path.join(data_dir,"network.json")
        self.auth_path = os.path.join(data_dir,"auth.json")
        self.map_path = os.path.join(data_dir,"map_positions.json")
        self.graph = Graph()

    def load_saved(self):
        try:
            if os.path.isfile(self.graph_path):
                self.graph = load_graph(self.graph_path)
            return True
        except StorageError as exc:
            print(exc)
            return False

    def set_pin_flow(self):
        if auth.is_configured(self.auth_path) and not self.authorize():
            return
        pin = getpass("New PIN (at least 4 characters): ")
        confirmation = getpass("Confirm PIN: ")
        if pin != confirmation:
            print("PINs do not match.")
        elif not auth.set_pin(self.auth_path,pin):
            print("PIN must be at least 4 characters.")
        else:
            print("Authorization PIN saved.")

    def authorize(self):
        if not auth.is_configured(self.auth_path):
            print("No PIN set. Run python main.py --set-pin.")
            return False
        ok = auth.verify_pin(self.auth_path,getpass("Authorization PIN: "))
        if not ok:
            print("Access denied")
        return ok

    def load_sample(self):
        self.graph = build_sample_graph()
        save_graph(self.graph,self.graph_path)
        write_json(self.map_path,POSITIONS)
        print("Illustrative sample loaded (not live data).")

    def location(self,prompt):
        names = self.graph.vertices()
        print("Locations:", " | ".join(f"{i+1}. {n}" for i,n in enumerate(names)))
        value = input(prompt).strip()
        if value.isdigit() and 1 <= int(value) <= len(names):
            return names[int(value)-1]
        return value

    def run(self):
        print("Community Flood Incident and Safe Route Mapping System (DEMO)")
        while True:
            try:
                choice = input("\n[1] Add Location  [2] Connect Locations  [3] Update Road Status\n[4] Find Available Route  [V] View Road Network  [5] Exit\nChoice: ").strip().lower()
                if choice == "5":
                    break
                if choice == "v":
                    for a,b,e in self.graph.edges():
                        print(f"{a} <-> {b}: {e.distance:.2f} km | {e.status} | {format_time(e.report_time)}")
                    continue
                if choice == "4":
                    r = find_route(self.graph,self.location("Start: "),self.location("Destination: "))
                    print(r.message)
                    if r.ok:
                        print(" -> ".join(r.path), f"({r.total_km:.2f} km)")
                        for a,b,e in r.segments:
                            print(a,b,format_time(e.report_time))
                        print(ROUTE_REMINDER)
                    continue
                if choice not in ("1","2","3"):
                    print("Invalid option")
                    continue
                if not self.authorize():
                    continue
                if choice == "1":
                    r = add_location(self.graph,input("Location name: "),True)
                elif choice == "2":
                    r = connect_locations(self.graph,self.location("First: "),self.location("Second: "),input("Distance (km): "),True)
                else:
                    a,b = self.location("First: "),self.location("Second: ")
                    s = input("1 Passable / 2 Flooded / 3 Temporarily Inaccessible: ").strip()
                    s = ALLOWED_STATUSES[int(s)-1] if s in ("1","2","3") else s
                    r = update_road_status(self.graph,True,a,b,s)
                print(r.message)
                if r.ok:
                    save_graph(self.graph,self.graph_path)
            except (EOFError,KeyboardInterrupt):
                print("\nStopped.")
                break
