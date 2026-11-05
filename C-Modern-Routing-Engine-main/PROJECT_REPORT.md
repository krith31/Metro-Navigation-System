# Delhi Metro Navigation System

Technical report for the completed C++17 teaching application.

## 1. Purpose and scope

The application accepts a starting station, destination and routing preference.
It finds a minimum-distance route, minimum-hop route or depth-first exploration
path, then reports distance, estimated time, hops, estimated fare and line changes.

The original checkout contained headers, tests, documentation and executables
but no source implementations. The completed project reconstructs the source
and a sample network from those requirements. It does not claim to recover
the original missing implementation or exact original dataset.

The bundled network has 40 stations, 41 undirected connections and five lines:
Yellow, Blue, Red, Green and Violet. Some connections combine real-world stops.
Distances, times and fare rules are illustrative. There are no live schedules,
official fare queries or external service dependencies.

## 2. Architecture

The design uses composition: objects contain or own the components they need.
There is no inheritance hierarchy.

| Component | Responsibility |
| --- | --- |
| Station | Station name, unique line names and interchange status |
| Edge | Destination, distance in km and time in minutes |
| Graph | Station metadata and undirected adjacency-list connections |
| RoutePlanner | Search algorithms, reconstruction, metrics and formatting |
| RouteResult | One route's output data and success flag |
| MetroSystem | Setup, user menu, station search and coordination |
| buildMetroNetwork | Constructs the bundled teaching dataset |

MetroSystem contains a Graph and owns a RoutePlanner through std::unique_ptr.
The planner contains its own Graph snapshot. Later changes to another graph
do not update that snapshot; create a new planner after changing the network.

Public declarations are in include/ and implementations are in src/. main.cpp
creates MetroSystem and invokes run(). CMake builds a reusable static metro_core
library for the application and tests.

## 3. Station and graph storage

Station contains a string name, vector of line names and interchange flag.
Default construction gives an unnamed station with no lines and a false flag.
Named construction rejects blank names and lines. addLine avoids duplicates
and marks a station as an interchange after a second unique line is added.
Equality compares names, which identify stations in Graph. Getters are const.

Graph stores two collections:

```cpp
map<string, Station> stations;
map<string, vector<Edge>> adjList;
```

The first stores station information; the second stores outgoing connections.
Adding an existing station merges line metadata without removing connections.
Graph keys are case-sensitive; the UI resolves case-insensitive input to them.

Each connection is stored twice: A's list contains B, and B's list contains A.
The edge counter counts the undirected pair once. The dataset therefore has
41 edges and 82 adjacency entries. Storage is O(V + E), excluding string lengths.

This is a simple graph. Re-adding a pair updates its distance and time in both
directions without changing the count. Missing endpoints, self-connections,
negative distances/times and non-finite distances are rejected before mutation.
Zero-weight edges are allowed. An unknown neighbor lookup returns an empty
list without insertion; getStation throws std::out_of_range for unknown names.

## 4. Algorithms and reconstruction

Dijkstra maintains tentative distances and a min-priority queue. An improved
distance updates the parent and adds a heap entry. Stale entries are discarded.
The graph rejects negative weights. Removing a non-stale destination entry
establishes its minimum distance. Distances determine the priority, not time.

BFS uses a FIFO queue and marks stations visited when they are enqueued. It
finds the fewest graph edges regardless of their distances or travel times.

DFS uses a stack of frames. Each frame records a station, its adjacency list
and the next neighbor to explore. It explores one unvisited neighbor at a time,
backtracking when necessary. It finds a path without an optimality guarantee.

Parent links rebuild the selected path backwards, then the list is reversed.
Unknown endpoints or unreachable destinations return found=false and an empty
path. An existing station queried against itself returns one station, zero
distance, zero time, zero hops and zero estimated fare.

In the supplied test graph, A-B-C-D-E has edge distances 2, 3, 1.5 and 4 km;
the direct A-E edge is 15 km. Dijkstra chooses four hops over 10.5 km. BFS
chooses one hop over 15 km. DFS's result depends on neighbor order.

### Complexity

With indexed adjacency and expected constant-time bookkeeping, BFS and DFS
take O(V + E); heap Dijkstra takes O((V + E) log V).

Here adjacency uses std::map, with O(log V) lookup comparisons. BFS obtains
adjacency once per processed station. DFS caches adjacency in each stack frame.
Their traversal bounds are expected O(V log V + E). Dijkstra remains
O((V + E) log V) on this simple graph. These bounds assume bounded string
comparison/hashing costs and bounded line counts. Hash-container bounds are
expected, not guarantees against pathological hash collisions.

Result construction scans path edges for metrics and reads line metadata for
transfer inference. With bounded lines per station its worst-case cost is
O(V log V + E). BFS/DFS bookkeeping is O(V); the lazy Dijkstra heap can hold
O(E) entries. The planner also stores an O(V + E) graph snapshot.

## 5. Route metrics and fare rules

RouteResult contains path, totalDistance, totalTime, totalStops, fare,
interchanges, algorithm and found. totalStops means connections travelled:
A-B-C has two hops, three stations and one intermediate station. Distance and
time are sums of selected edges. Integer time overflow raises an error.

| Distance (km) | Estimated fare (INR) |
| --- | ---: |
| 0 | 0 |
| Greater than 0, up to 2 | 10 |
| Greater than 2, up to 5 | 20 |
| Greater than 5, up to 12 | 30 |
| Greater than 12, up to 21 | 40 |
| Greater than 21, up to 32 | 50 |
| Greater than 32 | 60 |

Upper boundaries allow 1e-9 km tolerance for floating-point sum rounding.
These are fixed teaching rules, not current official prices. A zero-distance
journey has zero fare, including a synthetic zero-weight path. Times exclude
waiting, transfer penalties and delays. No algorithm independently optimizes
time, fare or transfers. Equal-cost alternatives depend on traversal order.

## 6. Interchanges and actual line changes

Five stations belong to multiple lines: Kashmere Gate, Rajiv Chowk,
Central Secretariat, Mandi House and Inderlok.

The planner derives possible lines for each edge from the common memberships
of its endpoints. It retains every line that could continue the current ride.
When none can continue onto the next segment, it records a line change at the
joining station and starts a new set of possible lines. Shared-line segments
therefore avoid unnecessary transfers.

Starting or finishing at an interchange does not count as a transfer. Passing
through one on the same line does not count either. For generic graphs whose
connected stations share no line name, the segment's line is unknown; no
transfer is invented across an unknown segment.

This is an inference model: Edge has no explicit service label. Parallel
services and complex operations need additional data. The route itself is
not chosen to minimize transfers.

## 7. Interactive application

Menu options provide station listing, an ordered line map, all three routing
algorithms, comparison, network statistics and adjacency display. Comparisons
show both a metrics table and the complete route from each algorithm.

Station input ignores case and extra whitespace. Exact names are accepted.
Unique partial names are resolved automatically; ambiguous names show numbered
choices. Levenshtein edit distance supplies up to three close typo suggestions.
The user selects a suggestion or enters a full name. :cancel returns to the
menu. Invalid menu input, blank station names and EOF are handled explicitly.

The map follows each line from an endpoint. This is appropriate to the bundled
dataset, whose five lines are chains. Branched lines need a richer map display.

## 8. Building and verification

Requires a C++17 compiler and the standard library. build.ps1 builds static
MinGW executables with warnings enabled, runs tests and publishes the binaries.
CMake 3.14+ is the portable alternative. Python 3 is optional for CLI tests.

```text
cmake -S . -B build
cmake --build build --config Release
cmake -E chdir build ctest -C Release --output-on-failure
```

Verified with GCC 14.2:

- 12 original tests covering stations, graph construction, algorithms and fares.
- 19 regression groups covering invalid metadata/edges, duplicate handling,
  unknown lookups, disconnected networks, same-station routes, relaxation,
  zero weights, fare boundaries, transfers, shared lines, snapshots and overflow.
- All 1,600 ordered station pairs checked against independent Floyd-Warshall
  weighted-distance and hop-count references. All returned paths and their
  metrics are checked, including DFS paths.
- Twenty seeded random graphs checked against the same reference, including
  disconnected components and zero-weight edges.
- 16 black-box CLI tests for every menu feature, normalization, partial names,
  ambiguous names, typo suggestions, cancellation, invalid input and EOF.

Original assertions are kept active in Release builds. Regression and Python
checks also remain active in every build mode. Tests require no third-party
framework. tools/generate_report.py can regenerate this PDF using ReportLab;
that optional documentation tool is separate from application dependencies.

## 9. Limitations and learning checkpoint

The application demonstrates graph algorithms, composition, encapsulation,
constructors, const functions, operator overloading, standard containers,
resource ownership and testing. It does not provide live schedules, a full
network, current official fares, service availability, accessibility routing,
time optimization or minimum-transfer optimization.

The learner has completed Modules 1 and 2. Teaching is paused before Module 3.
Resume with architecture, then graph representation, Dijkstra, BFS, DFS,
route details, execution and testing. Interview practice follows only after
the teaching modules are complete and doubts have been resolved.
