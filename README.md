# Community Flood Incident and Safe Route Mapping System

## Project Overview

The **Community Flood Incident and Safe Route Mapping System** is a Python-based application developed as a Data Structures and Algorithms (DSA) final project.

The system aims to help communities identify available alternative routes during flooding situations by representing locations and road connections through a weighted, undirected graph. It allows authorized users to add locations, connect roads, and update reported road conditions. Users can then search for the shortest available route while avoiding roads marked as flooded or temporarily inaccessible.

The application features a local web-based dashboard with an interactive map using OpenStreetMap, as well as a command-line interface.

## Project Objectives

The project aims to:

1. Represent selected community locations and connecting roads using Graph Data Structure.
2. Allow users to add locations and establish road connections with corresponding distances.
3. Record and update road conditions as Passable, Flooded, or Temporarily Inaccessible.
4. Implement Dijkstra's Algorithm to determine the shortest available route.
5. Exclude flooded and temporarily inaccessible roads from route calculations.
6. Notify users when no available route exists between selected locations.

## Project Features

- **Interactive Dashboard** – Displays the road network, location counts, and road conditions.
- **Location Management** – Allows authorized users to add new locations.
- **Road Connection Management** – Establishes connections between existing locations with corresponding distances.
- **Road Status Management** – Updates road conditions and records the date and time of reports.
- **Shortest Available Route Search** – Uses Dijkstra's Algorithm to calculate the shortest available path.
- **Road Network Visualization** – Displays road connections and their current reported conditions.
- **Input Validation** – Handles invalid entries, duplicate locations, incorrect distances, and unauthorized updates.
- **No-Route Notification** – Notifies users when no available path connects the selected locations.
- **Data Persistence** – Saves network information locally using JSON files.

## Data Structures and Algorithms Used

### Data Structures

- **Weighted, Undirected Graph** – Represents locations as vertices and roads as edges, with road distances as weights.
- **Adjacency List** – Stores the neighboring locations and their corresponding road distances, statuses, and report timestamps.
- **Dictionary** – Maps location names to their adjacency lists and stores route-search information.
- **List** – Maintains the unvisited vertices during route computation.
- **Distance Table** – Stores the tentative shortest distance from the starting location to every vertex.
- **Previous-Vertex Record** – Stores predecessor information to reconstruct the calculated route.

### Algorithm

**Dijkstra's Algorithm**

The system implements Dijkstra's Algorithm to determine the shortest available route based on road distances. During route computation, roads marked Flooded or Temporarily Inaccessible are excluded from consideration.

**Time Complexity:** O(V² + E)  
**Auxiliary Space Complexity:** O(V)

Where:
- V = Number of vertices (locations)
- E = Number of edges (roads)

## Technologies Used

- Python 3.12.16
- HTML
- CSS
- JavaScript
- JSON for local data storage
- OpenStreetMap for map visualization
- Python Standard Library
- Visual Studio Code for development

## Project Network

The sample Manila network consists of:

- 18 locations (vertices)
- 23 two-way road connections (edges)
- Three road conditions:
  - Passable
  - Flooded
  - Temporarily Inaccessible

## Repository Structure

```text
community-flood-safe-route-mapping-system/
│
├── README.md
│
└── Community Flood Incident and Safe Route Mapping System/
    │
    ├── documentation/
    │   └── Final Report.pdf
    │
    ├── presentation/
    │   └── Community Flood Incident and Safe Route Mapping System PPT
    │
    └── source code/
        └── flood_route_system/
            │
            ├── flood_system/
            ├── tests/
            ├── web/
            ├── main.py
            ├── web_app.py
            ├── cli.py
            ├── benchmark.py
            ├── trace_demo.py
            └── README.md
```

The source-code directory contains the application modules, web interface, testing files, and supporting resources.

## Installation and Setup

### Prerequisites

- Python 3 installed on your computer (Python 3.12.16 was used during testing).
- Visual Studio Code or another Python-compatible code editor.
- A modern web browser.
- Internet connection for loading OpenStreetMap street tiles.

### Steps

1. Clone or download this GitHub repository.
2. Extract the downloaded ZIP file if necessary.
3. Open the project in Visual Studio Code.
4. Open the integrated terminal.
5. Navigate to the application's source directory:

```bash
cd "Community Flood Incident and Safe Route Mapping System/source code/flood_route_system"
```

6. The application uses the Python Standard Library, so no additional third-party Python packages are required for the documented implementation.

## How to Run the System

### A. Launch the Web-Based Dashboard

For the initial demonstration, open a new terminal in the `flood_route_system` directory and execute:

```bash
python web_app.py --data-dir demo_data --load-sample
```

This loads the sample Manila network into a new demonstration data folder.

1. Open your web browser.
2. Navigate to:

   http://127.0.0.1:8000

3. Open the Authorization PIN section.
4. Enter and confirm a PIN containing at least four characters.
5. Save the authorization PIN.
6. You can now explore the dashboard and its functionalities.

### B. Restart the Application

After the initial setup, stop the server using `Ctrl + C` in the terminal.

To restart the application while retaining the saved demonstration data, execute:

```bash
python web_app.py --data-dir demo_data
```

Then reopen http://127.0.0.1:8000 in your browser.

**Important:** Do not use the `--load-sample` option when restarting if you want to retain your existing demonstration changes.

## Running the Automated Tests

To execute the bundled automated tests, navigate to the `flood_route_system` directory and run:

```bash
python -m unittest discover -s tests -t . -q
```

The project includes ten automated tests covering graph operations, route calculations, validation, persistence, sample data, and dashboard behavior.

## Testing and Results

The system underwent functional and performance testing.

The following results were documented:

- All 10 required test scenarios passed.
- All 10 bundled automated tests passed.
- All 18,360 independent route comparisons agreed with the Floyd–Warshall reference results.
- The slowest recorded route search on the sample network was 0.978 milliseconds.
- Flooded and temporarily inaccessible roads were excluded from the tested route results.
- The system successfully displayed a no-available-route notification when no eligible path existed.

## Scope and Limitations

The system is an academic prototype using an illustrative Manila road network.

The following limitations apply:

- Road conditions are manually reported and are not automatically detected.
- The system does not have a live flood-monitoring feed.
- It does not provide GPS tracking or turn-by-turn navigation.
- It does not forecast rainfall or calculate actual flood depth.
- The sample locations and road distances are illustrative and are not a verified survey of an actual barangay.
- The suggested routes depend on the accuracy and timeliness of the information entered by authorized users.
- The application does not guarantee that a displayed route is physically safe.

The system is intended for academic demonstration and should not be used as an authoritative real-world navigation or emergency-routing service.

## Project Documentation

The complete final software implementation report is available in the `documentation/` folder.

**Document:** Final Report.pdf

## Video Presentation

**DSA Final Project Video Presentation (MP4):**

[INSERT ACCESSIBLE GOOGLE DRIVE VIDEO LINK HERE]

The prerecorded presentation demonstrates the system's objectives, data structures, algorithms, software implementation, actual system operations, testing, and results.

## Project Information

**Institution:** Polytechnic University of the Philippines  
**College:** College of Engineering & Architecture  
**Department:** Department of Computer Engineering  
**Course:** Data Structures and Algorithms  
**Section:** BSCPE 2-3  
**Project Type:** Final Project  
**Submission Date:** December 20, 2026

**Submitted to:**  
Engr. Godofredo Avena

## Group Members

1. Caspillan, Rudylyn
2. Domasig, Verdhenz Apple
3. Espineda, Gian Annika
4. Gonzales, Elaine Zaire
5. Imperial, Rexchelle Ann
6. Lay, Sharlene May
7. Luna, Sybella Llorin
8. Luzano, Suzanne Sharrie
9. Maico, Princess Venice
10. Quezada, Rhexyruz

---

*Developed in partial fulfillment of the requirements for Data Structures and Algorithms (DSA), BSCPE 2-3.*
