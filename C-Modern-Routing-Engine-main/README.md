# Delhi Metro Navigation System

A complete C++17 command-line teaching project for graph-based route planning:
**40 stations, 5 lines and 41 bidirectional connections**. The missing source
implementations have been rebuilt against the supplied headers, tests and
documented requirements.

The network is illustrative. Some connections combine real-world stops;
distances, travel times and fare slabs are estimates. This is not a complete
or live passenger navigation service. The application needs no external packages.

## Run on Windows

```powershell
.\metro_app.exe
```

Example: select **3**, enter **Samaypur Badli**, then **Dwarka**. The program
prints the route, distance, estimated time, hops, fare and line changes.

## Build and test

### Windows with g++

Requires a C++17 compiler on PATH:

```powershell
.\build.ps1
.\metro_app.exe
```

The script compiles three executables with warnings enabled and static linking,
runs the C++ tests, runs CLI tests if `python` is available, then copies the
verified executables from `build/` into this directory. Use `-SkipTests` only
when you intentionally want to skip verification.

### CMake (Windows, Linux or macOS)

Requires CMake 3.14+ and a C++17 compiler:

```text
cmake -S . -B build
cmake --build build --config Release
cmake -E chdir build ctest -C Release --output-on-failure
```

With a single-configuration generator, run `build/metro_app` (or
`build/metro_app.exe` on Windows). With Visual Studio, run
`build/Release/metro_app.exe`. With MinGW, select `-G "MinGW Makefiles"` if needed.
Python 3 is optional; CMake registers the CLI tests when it finds an interpreter.

### Direct compilation

```text
g++ -std=c++17 -Wall -Wextra -Wpedantic -I include src/main.cpp src/Station.cpp src/Graph.cpp src/RoutePlanner.cpp src/MetroData.cpp src/MetroSystem.cpp -o metro_app
g++ -std=c++17 -Wall -Wextra -Wpedantic -I include src/Station.cpp src/Graph.cpp src/RoutePlanner.cpp tests/test_routes.cpp -o test_metro
g++ -std=c++17 -Wall -Wextra -Wpedantic -I include src/Station.cpp src/Graph.cpp src/RoutePlanner.cpp src/MetroData.cpp tests/test_regressions.cpp -o test_regressions
```

Run both C++ test executables, then optionally:

```text
python tests/test_cli.py ./metro_app
```

On Windows, add `.exe` to output filenames. MinGW's `-static` option produces
executables that do not need its runtime DLLs alongside them.

## Features and menu

| Option | Behavior |
| --- | --- |
| 1 | List stations and their lines |
| 2 | Show each line in connection order; `*` marks interchange stations |
| 3 | Dijkstra: minimum total distance |
| 4 | BFS: minimum connections travelled (hops) |
| 5 | DFS: explore deeply to find a path |
| 6 | Compare all three algorithms and their complete paths |
| 7 | Show graph and network statistics |
| 8 | Print the adjacency list with distances and times |
| 0 | Exit |

Station input ignores case and extra whitespace. Unique partial names are
accepted. Ambiguous names and small spelling mistakes produce numbered
suggestions; select a number or enter a full name. Enter `:cancel` at a station
prompt to return to the menu. End-of-input exits cleanly.

## Project structure

```text
include/
  Station.h          Station metadata
  Graph.h            Edge structure and adjacency-list graph
  RoutePlanner.h     Routing interface and RouteResult structure
  MetroSystem.h      Menu and application controller
  MetroData.h        Bundled teaching-network factory
src/
  Station.cpp        Constructors, getters, line registration and comparison
  Graph.cpp          Station merging, validated edges and lookups
  RoutePlanner.cpp   Algorithms, route metrics and transfer detection
  MetroSystem.cpp    Menu, input handling, map and search suggestions
  MetroData.cpp      All 40 stations and 41 sample connections
  main.cpp           Program entry point
tests/
  test_routes.cpp       The supplied 12 tests
  test_regressions.cpp  19 regression groups and independent route references
  test_cli.py           16 command-line tests
tools/
  generate_report.py    Rebuilds the printable report from PROJECT_REPORT.md
build.ps1            Windows build and verification script
CMakeLists.txt       Portable build and CTest configuration
PROJECT_REPORT.md    Implementation details and limitations
PROJECT_REPORT.pdf   Printable technical report
```

`MetroSystem` owns a `Graph` and a `unique_ptr<RoutePlanner>`. The planner stores
its own graph snapshot. Construct a new planner to use later network changes.

## Algorithm behavior

| Algorithm | Optimizes | Main structure | Guarantee |
| --- | --- | --- | --- |
| Dijkstra | Distance in km | Min-priority queue | Minimum distance with non-negative weights |
| BFS | Connections travelled | FIFO queue | Minimum hops |
| DFS | Exploration order | Stack of frames | A valid path if reachable |

`totalStops` counts edges travelled: A -> B -> C means **2 stops**, **3 stations**
and **1 intermediate station**. Time and fare are calculated after path selection.
The algorithms do not independently minimize time, fare or transfers. Equal-cost
routes may be resolved by traversal order.

The route output lists line changes inferred from consecutive stations' common
lines. Passing through an interchange on the same line does not count as a
transfer. The model has no explicit per-edge service label.

The usual indexed-graph bounds are O(V + E) for BFS/DFS and O((V + E) log V) for
Dijkstra. This implementation's graph uses `std::map`, adding lookup costs;
see the technical report for the actual implementation bounds.

## Demonstration fare rules

| Distance (km) | Estimated fare (INR) |
| --- | ---: |
| 0 | 0 |
| Greater than 0, up to 2 | 10 |
| Greater than 2, up to 5 | 20 |
| Greater than 5, up to 12 | 30 |
| Greater than 12, up to 21 | 40 |
| Greater than 21, up to 32 | 50 |
| Greater than 32 | 60 |

These fixed teaching rules do not claim to be current official fares. Stored
times exclude waiting, transfer penalties and service delays.

## Verification

Verified with GCC 14.2: **12 original tests, 19 regression groups and 16 CLI tests**.
All 1,600 ordered station pairs are checked against independent Floyd-Warshall
references for minimum distance and hops. All returned paths, including DFS,
are checked for valid edges and correct metrics. Twenty seeded random graphs
add coverage for disconnected components, cycles and zero weights.

Other checks cover duplicate stations and edges, invalid input, all fare
boundaries, actual line changes and planner snapshots. CLI tests exercise all
menu features, search suggestions, cancellation and EOF. C++ checks remain
active in Release builds. Python tests use only the standard library.
