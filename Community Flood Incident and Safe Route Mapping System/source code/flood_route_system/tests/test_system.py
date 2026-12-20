import json
import os
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
import web_app
from flood_system.graph import Graph
from flood_system.route_finding import find_route
from flood_system.road_status import update_road_status
from flood_system.sample_data import build_sample_graph, apply_demo_incidents, POSITIONS
from flood_system.storage import save_graph, load_graph


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.g = Graph()
        for n in "ABCD":
            self.g.add_vertex(n)
        for a,b,d in [("A","B",1),("B","D",1),("A","C",2),("C","D",2)]:
            self.g.add_edge(a,b,d)

    def test_shortest_path(self):
        r = find_route(self.g," a ","D")
        self.assertEqual(r.path,["A","B","D"])
        self.assertEqual(r.total_km,2)

    def test_flood_filter_and_no_route(self):
        update_road_status(self.g,True,"A","B","Flooded")
        self.assertEqual(find_route(self.g,"A","D").path,["A","C","D"])
        update_road_status(self.g,True,"A","C","Temporarily Inaccessible")
        self.assertEqual(find_route(self.g,"A","D").kind,"NO_ROUTE")
        self.assertTrue(self.g.check_invariants())

    def test_validation(self):
        self.assertFalse(self.g.add_vertex(" a "))
        self.assertFalse(self.g.add_edge("A","A",1))
        self.assertFalse(self.g.add_edge("B","C",float("nan")))
        self.assertFalse(self.g.add_edge("B","C",-1))
        self.assertFalse(update_road_status(self.g,False,"A","B","Flooded").ok)
        self.assertEqual(self.g.find_entry("A","B").status,"Passable")
        self.assertEqual(find_route(self.g,"A","A").kind,"SAME")
        self.assertEqual(find_route(self.g,"A","X").kind,"INVALID")

    def test_persistence(self):
        update_road_status(self.g,True,"A","B","Flooded")
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"network.json")
            save_graph(self.g,path); loaded=load_graph(path)
            self.assertEqual(loaded.find_entry("B","A"),self.g.find_entry("B","A"))
            self.assertEqual(find_route(loaded,"A","D").total_km,4)

    def test_demo(self):
        g=build_sample_graph(); apply_demo_incidents(g)
        self.assertEqual(g.vertex_count(),18); self.assertEqual(g.edge_count(),23)
        r=find_route(g,"Intramuros","Sample General Hospital")
        self.assertTrue(r.ok)
        self.assertEqual(r.path,["Intramuros","Ermita","Roxas Blvd","Malate","Sample General Hospital"])
        self.assertAlmostEqual(r.total_km,5.4)
        self.assertTrue(all(e.status=="Passable" for _,_,e in r.segments))


class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        web_app.STATE=web_app.State(self.temp.name)
        web_app.STATE.graph=build_sample_graph()
        web_app.STATE.positions=dict(POSITIONS)
        apply_demo_incidents(web_app.STATE.graph); web_app.STATE.save()
        self.server=ThreadingHTTPServer(("127.0.0.1",0),web_app.Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base=f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(); self.temp.cleanup()

    def request(self,path,payload=None):
        data=None if payload is None else json.dumps(payload).encode()
        req=Request(self.base+path,data=data,headers={"Content-Type":"application/json"})
        try:
            response=urlopen(req,timeout=5)
        except HTTPError as exc:
            response=exc
        with response:
            body=response.read()
            return response.status,body

    def api(self,action,payload=None):
        code,body=self.request("/api/"+action,payload)
        return code,json.loads(body)

    def test_dashboard_and_assets(self):
        for path,expected in (("/",b"Find Available Route"),("/style.css",b".map-panel"),("/app.js",b"calculateRoute")):
            code,body=self.request(path);self.assertEqual(code,200);self.assertIn(expected,body)
        code,data=self.api("network")
        self.assertEqual(code,200);self.assertEqual(len(data["locations"]),18);self.assertEqual(len(data["positions"]),18)
        self.assertEqual(sum(r["status"]=="Flooded" for r in data["roads"]),3)
        self.assertEqual(self.request("/missing")[0],404)

    def test_revised_dashboard(self):
        html = self.request("/")[1]
        self.assertIn(b"/pup.webp", html)
        self.assertNotIn(b"Demo locations, road distances", html)
        self.assertIn(b'id="water"', html)
        self.assertIn(b"requestAnimationFrame", self.request("/water.js")[1])
        self.assertIn(b"tile.openstreetmap.org", self.request("/app.js")[1])
        self.assertIn(b":active", self.request("/style.css")[1])
        with urlopen(self.base + "/pup.webp", timeout=5) as response:
            self.assertEqual(response.headers.get_content_type(), "image/webp")
            self.assertEqual(response.read()[8:12], b"WEBP")

    def test_connections_view(self):
        html=self.request("/")[1]
        self.assertIn(b"<small>Polytechnic University of the Philippines</small>",html)
        for gone in [b"NOT LIVE FLOOD DATA",b"Safety Reminder:",b"Graph-Based Route Mapping",b"OSRM"]:
            self.assertNotIn(gone,html)
        js=self.request("/app.js")[1]
        self.assertNotIn(b'api("directions"',js)
        self.assertIn(b'drawLine(selectedRoute[i-1],selectedRoute[i]',js)
        self.assertIn(b'drawLine(road.a,road.b,statusColors',js)

    def test_local_path_refresh(self):
        req={"start":"Intramuros","end":"Sample General Hospital"}
        data=self.api("route",req)[1]
        self.assertEqual(len(data["segments"]),4)
        self.assertAlmostEqual(data["total_km"],5.4)
        web_app.STATE.graph.set_status("Intramuros","Ermita","Flooded")
        new=self.api("route",req)[1]
        self.assertNotEqual(new.get("path"),data["path"])
        self.assertTrue(new.get("kind")=="NO_ROUTE" or (new["ok"] and all(x["status"]=="Passable" for x in new["segments"])))

    def test_web_route_and_authorized_edit(self):
        code,r=self.api("route",{"start":"Intramuros","end":"Sample General Hospital"})
        self.assertEqual(code,200);self.assertTrue(r["ok"]);self.assertAlmostEqual(r["total_km"],5.4)
        self.assertEqual(self.api("set-pin",{"new_pin":"1"})[0],400)
        self.assertEqual(self.api("set-pin",{"new_pin":"test123"})[0],200)
        place={"name":"Test Junction","lat":"14.584","lon":"120.994"}
        self.assertEqual(self.api("location",{**place,"pin":"wrong"})[0],403)
        self.assertEqual(self.api("location",{**place,"lat":"nan","pin":"test123"})[0],400)
        self.assertEqual(self.api("location",{**place,"pin":"test123"})[0],200)
        self.assertEqual(self.api("road",{"a":"Test Junction","b":"Sample General Hospital","distance":"0.7","pin":"test123"})[0],200)
        self.assertEqual(self.api("status",{"a":"Test Junction","b":"Sample General Hospital","status":"Flooded","pin":"wrong"})[0],403)
        self.assertEqual(self.api("status",{"a":"Test Junction","b":"Sample General Hospital","status":"Flooded","pin":"test123"})[0],200)
        code,r=self.api("route",{"start":"Test Junction","end":"Sample General Hospital"})
        self.assertEqual(r["kind"],"NO_ROUTE")
        reload=web_app.State(self.temp.name);reload.load()
        self.assertEqual(reload.positions["Test Junction"],[14.584,120.994])
        self.assertEqual(reload.graph.find_entry("Test Junction","Sample General Hospital").status,"Flooded")
        self.assertEqual(self.api("set-pin",{"new_pin":"new-pin","pin":"wrong"})[0],403)
        self.assertEqual(self.api("set-pin",{"new_pin":"new-pin","pin":"test123"})[0],200)


if __name__ == "__main__":
    unittest.main()
