# Community Flood Incident and Safe Route Mapping System
Graph-based academic prototype (Data Structures and Algorithms) — weighted, undirected graph stored as an
**adjacency list**, with **Dijkstra's algorithm** (unvisited set + minimum-distance scanning) that skips roads
reported *Flooded* or *Temporarily Inaccessible*.

> All sample locations, roads and distances are **ILLUSTRATIVE** and are *not* verified Manila road data.
> Route results depend on user-entered reports and **do not guarantee actual road safety**.

## 0. Web version (updated dashboard)

**Updating from the previous ZIP on Windows** — Stop the old server with Ctrl+C.
Extract this ZIP separately. Copy the entire new `web` and `flood_system` folders and `web_app.py`
into your existing `flood_route_system` folder, replacing the matching files.
Keep your existing `data` folder. Run `python web_app.py` or double-click
`Start Dashboard.bat` if you also copied the launcher. Press Ctrl+F5 in the browser.


**Quick start in VS Code (Windows):**

1. Extract the ZIP to a new folder, then use **File → Open Folder** and choose the
   `flood_route_system` folder containing `web_app.py`.
2. Open Terminal → New Terminal. Verify `python --version`.
3. For the first demo launch:
   ```powershell
   python web_app.py --load-sample
   ```
4. Open **http://127.0.0.1:8000** in Edge or Chrome. The web dashboard automatically
   calculates an illustrative route from Intramuros to Sample General Hospital.
5. Click **Authorization PIN** to create a PIN of at least four characters before
   editing. Route searches and viewing the road network need no PIN.
6. Press Ctrl+C in the terminal to stop the server. For later launches:
   ```powershell
   python web_app.py
   ```

If the default port is busy, use `python web_app.py --port 8001` and open
http://127.0.0.1:8001. No third-party Python packages or JavaScript libraries are required.
The app serves its bundled assets locally.

**Important:** `--load-sample` intentionally replaces the network and associated map
positions with illustrative data (18 locations, 23 roads, including 3 flooded and 2
temporarily inaccessible roads for the web demo); it does not overwrite the PIN.
Use a fresh folder or back up any existing `data/` folder first. The original six supplied
files referenced missing subdirectories. This complete package reconstructs those Python
modules from the README and the supplied scripts, and creates the new web UI. The exact
original graph sample and storage schema were not provided, so compatibility with
older saved JSON/PIN files cannot be guaranteed. The supplied `main.py`,
`benchmark.py`, and `trace_demo.py` remain unchanged.

### Dashboard features

- PUP seal supplied with this revision, animated water contours, 30% transparent
  cards and inset hover/press feedback. System reduced-motion settings are respected.
- The Manila street map uses [OpenStreetMap](https://www.openstreetmap.org/copyright).
  The browser requests visible map tiles over the internet. No API key is required.
- Drag to pan, zoom with the wheel or +/−, and click a marker to inspect it.
  If tiles fail, check the internet connection and click **Retry**. Local graph
  searches still work without the background. The app does not generate fake streets.
- Colored lines connect graph locations directly. Green means passable, red means
  flooded, and amber means temporarily inaccessible. Dijkstra highlights the shortest
  passable path in blue using stored distances. The result lists stops, total distance,
  segment count and report times. It does not provide street navigation.
- Find a route; inspect and filter roads; update status; add locations with optional
  coordinates; connect locations; create/change PIN. Changes refresh the map and counts.
- Coordinates are stored separately in `data/map_positions.json`. Locations without
  coordinates remain routable but cannot be drawn. Sample positions are approximate.
  The basemap does not supply live flood reports.
- The app binds only to 127.0.0.1. It is a local academic demonstration, not a public
  emergency navigation service or a live flood monitoring system.

## 1. Setup and run
Requires **Python 3.8+** (developed/tested on 3.12). No third-party packages.

```
python main.py --set-pin          # once: create the authorization PIN (min. 4 characters)
python main.py --load-sample      # load the 18-location sample network and start the menu
python main.py                    # normal start: loads the saved network (data/network.json)
python main.py --data-dir DIR     # optional: keep data somewhere else
python -m unittest discover -s tests -t . -v     # run all tests
python benchmark.py               # measure route-search time
python trace_demo.py              # print Dijkstra step by step
```
The PIN is stored only as a salted PBKDF2 hash in `data/auth.json` (never in source). Do not commit `data/`.

## 2. Files and modules
| File | Report module / role |
|---|---|
| `flood_system/graph.py` | The data structure: `Graph` (adjacency list), `RoadEntry`, invariant checker |
| `flood_system/location_management.py` | Module 1 – Add Location (Algorithm 1) |
| `flood_system/road_connection.py` | Module 2 – Connect Locations (Algorithm 2) |
| `flood_system/road_status.py` | Module 3 – Update Road Status (Algorithm 3); the only code that changes a status |
| `flood_system/route_finding.py` | Module 4 – Find Available Route, Dijkstra (Algorithm 4); read-only |
| `flood_system/validation_notification.py` | Module 5 – input checks, messages, formatting |
| `flood_system/cli.py`, `main.py` | Menu / user interface |
| `flood_system/storage.py`, `flood_system/auth.py` | JSON persistence, PIN authorization (**our implementation decisions**) |
| `flood_system/sample_data.py` | Illustrative sample networks |
| `tests/`, `benchmark.py`, `trace_demo.py` | Tests, timing, algorithm trace |
| `web/index.html`, `web/style.css`, `web/app.js` | Updated dashboard, textured styling and map interaction |
| `TEST_RESULTS.txt` | Results of the included unit and HTTP integration tests |

## 3. How the graph works
```
adjacency["Barangay Hall"]       -> [ RoadEntry(neighbor="Main Street Corner", 0.30, "Passable", None), ... ]
adjacency["Main Street Corner"]  -> [ RoadEntry(neighbor="Barangay Hall",      0.30, "Passable", None), ... ]
```
* A road is stored **twice** (one entry per endpoint). `Graph.set_status()` checks that both entries exist and
  the status is valid, and only then writes the **same** status and **one** timestamp into both.
* Validation always happens **before** modification, so a rejected operation never changes the graph.
* `Graph.check_invariants()` verifies the 7 invariants (unique names, valid endpoints, symmetric entries,
  positive distances, valid statuses, valid times, every non-Passable road has a report time). Included tests check it after graph updates, and the loader runs it on every file read.

**Why a graph?** Roads join locations in many directions with several paths between places. A linked list gives
each item only one "next", so it cannot show junctions or two paths between the same places. A tree has exactly
one path between two nodes and no loops, so one flooded road would leave no alternative. An adjacency list
stores only roads that exist.

## 4. Dijkstra as implemented (`route_finding.py`)
1. `dist[v] = INFINITY`, `previous[v] = None` for all vertices; `dist[start] = 0`; `unvisited` = all vertices.
2. **Select**: scan `unvisited` for the smallest `dist` (strict `<`, so ties go to the earliest-added location).
   If that distance is INFINITY, stop (nothing else is reachable). Remove it; if it is the destination, stop.
3. **Exclude + relax**: for each adjacency entry, skip it unless its status is Passable; otherwise lower the
   neighbor's `dist`/`previous` if the path through the selected vertex is shorter.
4. **No route** if `dist[destination]` is still INFINITY; otherwise **rebuild** the path by following
   `previous` from the destination back to the start.

### Complexity of the code as written (V = locations, E = roads, d = largest number of roads at one location)
| Operation | Time | Auxiliary space | Reason |
|---|---|---|---|
| Add location | O(1) average (plus O(L) to clean a name of L characters) | O(1) | dictionary lookup/insert |
| Connect locations | O(d) | O(1) | `find_entry` scans one list to detect a duplicate; append is O(1) |
| Update road status | O(d) | O(1) | two `find_entry` scans, then two assignments |
| Find route, worst case | **O(V² + E)** | **O(V)** | V passes × O(V) scan (+ O(V) list removal) = O(V²); each adjacency entry is examined once from each end = O(2E) |
| Find route, best case | O(V) | O(V) | initialization is O(V); destination adjacent to start is selected in the 2nd pass; invalid/same-location checks are O(1) |
| Save / load | O(V + E) (load also runs the O(E·d) invariant check) | O(V + E) | whole network is written/read |
The route search uses no priority queue, so this matches the O(V² + E) stated in the report. A binary-heap version
would be O((V + E) log V), but is not what the code does.

## 5. Measured performance (run `python benchmark.py`; your own machine will differ)
Sample network (18 locations, 23 roads): every one of the 306 start/destination pairs was timed repeatedly; the
slowest single search was well below the 2-second target. The benchmark prints the exact figures.

## 6. User manual
1. Start: `python main.py --load-sample` (first time: `python main.py --set-pin`).
2. **[1] Add Location** → enter PIN → type the name. **[2] Connect Locations** → PIN → two locations (name or number) → distance in km.
3. **[3] Update Road Status** → PIN **first** → the two locations of the road → status 1/2/3. The status and the report date/time are shown.
4. **[4] Find Available Route** (no PIN needed) → start and destination → ordered route, total km, the latest report of each road used, and the safety reminder; or "No available route found".
5. **[V] View Road Network** lists every location with its roads, distances, statuses and latest report times.
6. **[5] Exit.** Changes are saved automatically after every accepted operation and reloaded on the next start.

| Message | Meaning / remedy |
|---|---|
| Invalid location name | The name was empty |
| Location already exists | Same name (ignoring capitals/extra spaces) already in the network |
| Location not found | A typed location is not in the network – check the list |
| Invalid road connection | Both ends are the same location |
| Road already exists | These two locations are already joined |
| Invalid distance | Must be a number greater than zero |
| Invalid status | Choose 1, 2 or 3 |
| Road connection not found | No road joins those two locations |
| Access denied | Wrong PIN – nothing was changed |
| Invalid location | Search used an unknown location, or the network is empty |
| You are already at the destination | Start and destination are the same |
| No available route found | Every possible path uses a Flooded/Temporarily Inaccessible road |

## 7. Decisions the report left open (our choices — state these as implementation decisions in Chapter 3/4)
Python 3 standard library only · JSON storage · PIN (PBKDF2 hash) authorization · the PIN also protects Add and
Connect (report: "the safer choice") · extra `[V] View Road Network` line under the five menu options · start-up
loads the saved file, sample only via `--load-sample` · names are case- and extra-space-insensitive · a new road is
Passable with report time NONE · setting a road to its current status is accepted and refreshes the time ·
timestamps are local time `YYYY-MM-DD HH:MM:SS` · route reminder wording (below) · the PIN is asked per action.

## 8. Known limitations
Two-way roads only, and only one road between two locations; sample data is invented; reports are not verified;
the PIN scheme is basic (no accounts, no lockout, no audit log) and suited to an academic prototype; no
simultaneous-user protection if two programs edit the same file; one graph file, no history of past reports. The street basemap depends on internet access and tile-provider availability. There is no live GPS tracking, geocoding or automatic rerouting.
