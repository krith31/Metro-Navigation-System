# Thinking Like a Route Planner
## Understand the project before explaining the algorithms

Imagine asking a friend for a journey with the least walking. Another friend asks for the fewest changes of direction. Both friends can use the same map and choose different journeys. A route becomes "best" only after we agree on what we want to minimize. This project turns that everyday decision into a precise search problem.

### What the application actually solves
You supply a starting station, a destination and a preference. The application searches a stored transport network. Dijkstra minimizes total distance; breadth-first search, or BFS, minimizes the number of connections travelled. Depth-first search, or DFS, demonstrates how to find a path by exploring one direction deeply. Time, fare and line changes describe the selected path afterward; they are not three additional objectives being optimized.

The current dataset contains 40 stations, 41 bidirectional connections and five line labels: Yellow, Blue, Red, Green and Violet. Forty is the size of the sample, not an algorithmic limit. Some connections compress intermediate real-world stops, and distances, times and fares are illustrative. Therefore the program's hop count describes this graph, not necessarily the number of stops on a real metro journey. Correct search logic and accurate real-world data are separate requirements.

### First prepare the map; then answer a request
[diagram:execution]

The upper row happens once at startup. The program creates MetroSystem, loads the station and connection data into Graph, then creates RoutePlanner with a copy of that network. The lower row happens for each journey request. The user chooses an objective and two stations; the planner searches its snapshot, packages an answer and displays it. The menu then allows another request. Loading the map and searching it are different stages.

### Why divide the work into these objects?
Station describes a place: its name and line memberships. Edge describes one connection: its destination, distance and estimated time. Graph organizes the places and their connections. RoutePlanner reasons about paths. MetroSystem handles interaction and coordination, while RouteResult holds the answer to one request. This division keeps a station's identity separate from network topology, and network storage separate from search strategy.

These relationships are examples of composition: an object contains or owns the components it needs. MetroSystem owns its planner, whose lifetime is managed automatically. The planner's graph is an independent snapshot. Changing the original graph later requires constructing a new planner to use that change. A shared read-only graph could avoid copying, but would require clear lifetime and update rules. This design chooses a simple, stable view of the network.

> **Explain it aloud:** "My project is a C++ route planner using a simplified metro network. A user chooses stations and a routing goal. I represent the network as connected stations, select a path using the appropriate algorithm, then calculate the journey details. The interesting problem is that minimum distance and minimum stops can lead to different answers."

<!-- PAGE -->
# Turn a metro map into a searchable network
## The shared idea behind all three searches

Imagine keeping an address book for a neighborhood. Under each person's name, you list their immediate neighbors. To discover a route, you repeatedly ask, "Where can I go next from here?" You need those local connections; a list of place names alone cannot answer a journey question.

### Places, connections and numerical costs
A place is called a vertex or node. A direct connection is an edge. A numerical cost attached to an edge is a weight. Here distance is the weight Dijkstra optimizes. Time is a second stored attribute. Bidirectional travel makes the graph undirected: a connection from A to B can also be travelled from B to A. A path is an ordered sequence whose consecutive stations have connecting edges.

### One small example that reveals the real challenge
[diagram:network]

This is the small graph used by the supplied tests. The upper journey is A-B-C-D-E: 2 + 3 + 1.5 + 4 = 10.5 km over four connections. The lower connection reaches E directly in 15 km over one connection. Fewer connections can mean more distance. The algorithms must compare the cost specified by the question instead of treating every meaning of "shortest" as interchangeable.

### What the graph remembers
The graph maintains a station directory and a neighbor directory. The station directory answers "What lines serve C?" The neighbor directory answers "Which places connect directly to C, and at what cost?" In this example C's neighbors are B and D. The planner already has both directories inside its graph snapshot; it does not download station information during a search.

Each undirected connection appears in two neighbor lists. A-B appears under A and under B, but is counted as one connection. Thus 41 connections produce 82 adjacency entries in the bundled network. Adding the same station again merges its line memberships. Adding an existing station pair updates its stored distance and time in both directions rather than creating a second parallel edge.

### Why this representation makes sense
Most stations connect to only a few other stations. A neighbor list stores those actual connections without allocating a slot for every possible station pair. If V means stations and E means undirected connections, storage grows as O(V + E). An adjacency matrix instead reserves V times V slots: O(V squared). A matrix gives direct pair lookup and can suit dense graphs, but wastes space when most station pairs are not neighbors.

### Boundaries that make later reasoning trustworthy
Both endpoints must exist before a connection is added. Negative or non-finite distances, negative times and self-connections are rejected. Zero costs are allowed. A missing neighbor lookup returns an empty list without creating a station; a direct request for unknown station metadata raises an error. The named station directory merges repeated names, while the user interface resolves capitalization and extra spaces before searching.

**Interview challenge - why not store every possible route?** A network with branches and cycles can have an enormous number of paths. Storing all of them repeats the same prefixes and becomes impractical. Storing only local connections lets each search discover what it needs, while remembering compact progress information.

<!-- PAGE -->
# Dijkstra: trust the nearest unfinished place
## Problem, intuition, approach and a chronological dry run

Suppose you are sending a messenger from A to E and pay for every kilometer. A direct road exists, but it may cost more than several short roads combined. The problem is to find the smallest sum of distances, not the smallest individual edge or fewest stops.

### Discover the idea through a growing wave
Imagine a wave spreading from A, travelling one kilometer per unit of progress. Nearby stations are reached before farther ones. If all distances are non-negative, a journey cannot become cheaper merely by extending it. This suggests expanding the unfinished station with the smallest total distance from the start.

The phrase "from the start" is crucial. Choosing the shortest next edge alone can fail: an edge costing 1 after a 100 km detour is worse than an edge costing 3 after a 2 km journey. Dijkstra compares accumulated journey costs. It keeps the best route discovered so far to each station and improves that proposal whenever a better route appears. This improvement is called relaxation.

### What information needs to be remembered?
For each station, remember its cheapest known distance and the station immediately before it on that proposed route. Unknown distances begin as "not reached yet." A priority structure keeps the smallest proposal available without repeatedly scanning all unfinished stations. In this project that structure is a min-heap. Think of it as a task tray that always hands back the cheapest pending journey.

### Dry run on the graph from page 2
Start at A with cost 0. In the table, "pending" shows proposals in increasing cost order for explanation; the physical heap need not be fully sorted. A proposal becomes safe when it is removed as the cheapest current one. Discovering a destination and confirming its best distance are different events.

| Station chosen | New knowledge and the reason | Pending proposals |
| --- | --- | --- |
| A at 0 | Discover B at 2 and E at 15. E is only a proposal. | B: 2; E: 15 |
| B at 2 | Going through B reaches C at 2 + 3 = 5. | C: 5; E: 15 |
| C at 5 | Going through C reaches D at 5 + 1.5 = 6.5. | D: 6.5; E: 15 |
| D at 6.5 | Reach E at 6.5 + 4 = 10.5. Improve its old cost of 15. | E: 10.5; E: 15 |
| E at 10.5 | The cheapest current proposal is the destination. Its distance is confirmed. | Stop; old E: 15 is unused. |

When E's proposal improves, its predecessor changes from A to D. The final predecessor chain is E-D-C-B-A. Reading that chain backward gives A-B-C-D-E. Remembering predecessors avoids copying every partial path whenever a new possibility is discovered.

### Why keep an obsolete proposal at all?
The implementation adds a new heap entry after an improvement instead of editing an older entry already inside the heap. If an old entry is later removed, its distance no longer matches the best known distance, so it is skipped. These stale entries are harmless because they never drive new exploration. In this dry run the search ends before the old E entry needs to be removed.

**Pause and predict:** Should the program stop when it first sees E at 15? No. That is only the first discovered route. The later proposal of 10.5 shows exactly why early discovery is insufficient. The safe stopping event is removing the destination as the cheapest non-stale proposal.

<!-- PAGE -->
# Why Dijkstra's choice is safe
## Correctness, growth of work and interview challenges

### Why a confirmed distance cannot become cheaper
Suppose X is the cheapest unfinished proposal, but someone claims there is an even cheaper route to X that we have not finished exploring. Follow that claimed route from the start until its first unfinished station Y. The earlier part has already been processed, so the algorithm would already have proposed a cost to Y no greater than that route's prefix. Because remaining distances cannot be negative, that prefix cannot cost more than the whole claimed cheaper route to X.

Then Y would have a proposal cheaper than the one chosen for X. But X was chosen as the cheapest unfinished proposal. This contradiction explains the safe decision. The rule "every confirmed distance is final" stays true as the search grows; a fact maintained throughout an algorithm is called an invariant. Dijkstra's greedy choice is justified by non-negative weights, not by how convincing one example looks.

### What happens as the network grows?
The search checks connections from reached stations and improves distance proposals. A heap avoids repeatedly searching the entire station directory for the cheapest unfinished entry. Each heap insertion or removal takes logarithmic work: growing the network greatly increases available entries without increasing the number of heap levels at the same rate.

For a simple graph, the standard heap bound is O((V + E) log V). This project's graph uses a station-name map, so reading a neighbor list also costs O(log V) comparisons; the overall Dijkstra bound remains O((V + E) log V), assuming expected constant-time hash bookkeeping and bounded name costs. Distances and predecessors use O(V) memory. Its lazy heap can hold O(E) entries because old proposals remain. The planner separately owns an O(V + E) network snapshot.

### Alternatives and the conditions they need
A simpler Dijkstra implementation could scan all unfinished stations each time, taking O(V squared + E). That can be reasonable for small or dense graphs, but the heap avoids those repeated full scans in sparse networks. BFS is simpler when every connection has the same cost: then minimizing edge count also minimizes distance. Bellman-Ford handles negative edges in suitable directed graphs without reachable negative cycles, but takes O(VE) time.

### Boundaries that affect the guarantee
The graph rejects negative distances because the safe-order argument would fail. In an undirected graph, a negative edge also permits a negative-cost round trip, so repeatedly travelling it destroys a finite minimum-walk cost. Zero-weight edges are fine. Equal-distance routes may produce different station sequences; minimum distance does not promise minimum stops as a tie-breaker.

An unknown endpoint or a disconnected destination returns no route. A known station queried against itself returns one station and zero travel. The current distance calculation assumes route sums remain representable as finite numbers; extremely large synthetic floating-point weights need additional overflow handling.

### Interview follow-ups: explain the reason
**Can I mark a station finished when I first discover it?** No. E was first discovered at 15 and later improved to 10.5. Discovery means we found a possibility. Removing the cheapest current proposal is what makes its distance safe to finalize.

**Can this find the fastest journey?** The idea can minimize time if time becomes the search weight and those costs are non-negative and additive. The present implementation prioritizes distance. Adding times afterward reports how long its chosen route takes; it does not turn it into a fastest-route search.

> **Explain it aloud:** "I keep the cheapest journey found so far to each station and always expand the smallest pending total. Non-negative distances make that choice safe: an unfinished detour cannot later reduce a confirmed cost. A heap avoids rescanning every station. The usual time bound is O((V + E) log V); my lazy heap can use O(E) extra space, plus station bookkeeping."

<!-- PAGE -->
# BFS: search outward one connection at a time
## Minimum hops is a different problem

Imagine spreading a message to friends, then to their friends. People one friendship away hear it before people two friendships away. This layered search finds the fewest connections, regardless of kilometer values. One connection travelled is one hop.

### Intuition and conceptual approach
Group stations by their hop count from A. A is layer 0; its neighbors form layer 1, and their undiscovered neighbors form layer 2. A first-in, first-out queue processes earlier arrivals before newly added stations. Marking a station discovered when it joins the queue prevents duplicate entries and repeated exploration. Its first predecessor is remembered.

### Dry run: the same graph, a different answer
Use the page 2 graph, considering B before E among A's neighbors. The next waiting station is at the queue's left. E is discovered while processing A; this implementation returns when E is removed later.

| Action | What becomes known | Queue afterward |
| --- | --- | --- |
| Start with A | A needs zero hops. | A |
| Process A | B and E are one hop away. Their predecessor is A. | B, E |
| Process B | C is two hops away; A was already discovered. | E, C |
| Process E | Destination reached at one hop. Return A-E. | Stop |

The result is one hop and 15 km. Dijkstra's four-hop route was shorter in kilometers; BFS correctly answers a different question. Exploring through C cannot improve this answer to zero hops.

### Why the first discovery gives a minimum hop count
When layer k is processed, all earlier layers have already been processed. If a newly discovered station needed fewer than k + 1 edges, an earlier layer would already have reached it. First discovery therefore gives minimum hops. This is the invariant preserved by queue order; unequal kilometer values do not affect the argument.

### Complexity and an alternative
Each station enters the queue once and its connections are scanned once. Indexed adjacency gives O(V + E) time and O(V) extra space for the queue, discoveries and predecessors. Here name-map lookups add logarithmic work per processed station: expected O(V log V + E). Integer IDs and indexed adjacency could recover the usual bound with constant-time bookkeeping.

Dijkstra with unit-cost edges also finds minimum hops, but its heap adds unnecessary ordering. BFS ignores kilometer weights; it minimizes distance as well only when the edge costs make that equivalence valid, for example when every edge has the same non-negative distance.

### Edge cases and interview follow-ups
**What about cycles or disconnected stations?** Discovered stations are not enqueued again, so cycles terminate. An empty queue means the reachable component is exhausted. Unknown endpoints fail; identical valid endpoints return zero hops.

**Does BFS break equal-hop ties by distance?** No. Neighbor order can determine the first equal-hop route found. Minimizing distance among minimum-hop paths requires an additional comparison rule.

> **Explain it aloud:** "I explore layers of hop count using a FIFO queue. A shorter-hop route would have been discovered in an earlier layer, so first discovery is safe. Remembering discoveries prevents repeated work; predecessors recover the path. Textbook time is O(V + E), with O(V) extra space. My name-map lookups add overhead."

<!-- PAGE -->
# DFS: follow one corridor, then backtrack
## Find a path without promising the best one

Imagine searching a building: follow a corridor until it ends, then return to a junction with an unexplored branch. This is depth-first search. Its task here is to find a path, without comparing journey distances or hop counts.

### Intuition and the information worth keeping
Remember the current corridor and each junction's next unexplored branch. A stack handles the most recent station first. Its frames remember unfinished choices; a visited record prevents cycles, and predecessors record how stations were reached.

### Dry run with a genuine dead end
[diagram:dfs]

Search S to T through L first. X is a dead end. The newest stack entry is at the right.

| Decision and reason | Current stack |
| --- | --- |
| Enter S, take the first branch L. | S, L |
| Continue deeply to X. | S, L, X |
| X and L have no unvisited continuation; backtrack. | S |
| Resume S's next unexplored branch R. | S, R |
| Reach T; recover the successful path S-R-T. | S, R, T |

L and X were visited but are absent from the returned path. Predecessors recover the successful chain; exploration history includes unsuccessful branches too. X remains marked visited after backtracking.

### Why it finds a path, and why that path may be longer
Every discovered station is reachable through its predecessor. Frames eventually try every neighbor unless the target is found first; backtracking preserves unfinished choices. An empty stack therefore means the reachable component is exhausted. Marked stations' choices remain on the stack or have already been exhausted, so revisiting them adds no reachability information.

Reachability does not establish optimality. In the page 2 graph, trying A-B first finds 10.5 km; trying A-E first finds 15 km. A favorable traversal order cannot establish a shortest-path guarantee.

### Complexity, alternatives and limitations
Each station is discovered once and each connection is checked a bounded number of times. Indexed traversal takes O(V + E) time and O(V) extra space. This implementation caches adjacency in frames; name-map access gives expected O(V log V + E) work. A long chain can require O(V) frames.

Recursive DFS has the same asymptotic bounds, but deep chains can exhaust the call stack. Explicit frames avoid that recursion limit, not the need for memory. Choose BFS for minimum hops and Dijkstra for non-negative weighted distance. DFS is not universally faster just because some targets are found early.

**Does DFS list every path?** No: visited stations create no new frame, which also stops cycles. Listing all simple paths needs different backtracking and can take exponential work. Identical valid endpoints succeed immediately; missing endpoints or an exhausted disconnected search return no route.

> **Explain it aloud:** "DFS follows a branch and backtracks at dead ends, remembering unfinished choices. Visited information prevents cycles. Exhausting every reachable branch ensures a reachable target is found, but the first path may be longer. Textbook time is O(V + E), with O(V) extra space."

<!-- PAGE -->
# Turn the chosen path into journey details
## Reconstruction, estimated time, fare and line changes

Think of a route as a receipt listing the journey's legs. First choose which legs belong on the receipt; then add their costs. This distinction explains where time comes from and why displaying a number does not mean that number was minimized.

### Reconstruct the journey instead of storing every partial route
The search remembers one predecessor for each discovered station, updating it when Dijkstra finds a cheaper proposal. For the distance example, start at E, follow D, C, B and A, then reverse that chain. Each predecessor represents an actual connection discovered during search. A failed search has no destination chain and returns no route. A same-station journey has just one station and no legs to add.

### Dry run with values from the bundled dataset
[diagram:journey]

For New Delhi-Rajiv Chowk-Patel Chowk, the planner adds stored edge attributes: distance is 1.1 + 1.3 = 2.4 km; time is 2 + 2 = 4 minutes. Three listed stations mean two connections travelled and one intermediate station. In this project the field called "stops" counts those two connections. Time is supplied with each edge; it is not inferred from distance or fetched from a live timetable.

The demonstration fare for 2.4 km is INR 20. The rules are: zero distance costs zero; positive distances up to 2, 5, 12, 21 and 32 km cost INR 10, 20, 30, 40 and 50 respectively; distances above 32 km cost INR 60. These are fixed sample rules. A tiny numerical tolerance keeps rounding of a boundary sum from accidentally selecting the next slab. Stored times exclude waiting, transfer penalties and delays.

### An interchange is a place; a transfer is an event
Rajiv Chowk belongs to Yellow and Blue, but this particular route stays on Yellow, so no transfer is needed. For a different example, suppose A belongs to Yellow, B belongs to Yellow and Blue, and C belongs to Blue. A-B can use Yellow; B-C can use Blue. The planner therefore reports a line change at B. Starting or ending at B alone would not create a transfer event.

The implementation infers each segment's possible lines from the lines shared by its endpoints. It retains every line that can continue the current ride; if none can continue onto the next segment, it records a change and starts a new set. This avoids inventing a transfer just because an interchange appears on the path. The assumption is that shared memberships identify usable segment lines. With no shared line metadata, the code treats that segment as unknown and does not invent a transfer across it.

### What the approach guarantees, and its limitations
Adding the selected edges gives the path's stored totals because every travelled leg is included exactly once. The integer time total is checked for overflow. A single pass over legs would be linear with direct edge access; this implementation searches neighbor lists and name maps during result construction, giving O(V log V + E) worst-case work with bounded line counts. The result itself needs O(path length) storage.

An explicit line ID on each edge would be a stronger model for parallel services. Minimum-transfer routing would additionally need a search state that includes the current line, because arriving at the same station on different lines can lead to different future transfer costs. Merely reporting transfers after distance search does not optimize them.

> **Explain it aloud:** "Once the algorithm chooses a path, I recover its station sequence and sum the stored distance and time of each leg. Fare follows sample distance slabs. I infer line changes from consecutive stations' memberships. These values describe the selected path; a fastest-route or minimum-transfer objective would need a different search model."

<!-- PAGE -->
# Defend the reasoning, not a memorized script
## Testing, limitations and progressively deeper questions

### How do you know the answers are right?
A dry run explains one input; it cannot prove every valid case. The earlier arguments establish guarantees under their assumptions. Tests then challenge the implementation: Do predecessor chains use existing edges? Do totals match those edges? Does the result satisfy its objective? Does a failed search remain a failure rather than inventing a station?

The 12 supplied tests include the conflicting 10.5 km/four-hop and 15 km/one-hop routes. Nineteen regression groups cover disconnected networks, zero weights, duplicates, fare boundaries, transfers, snapshots and invalid data. An independent Floyd-Warshall reference checks minimum distances and hops for all 1,600 ordered station pairs; DFS paths are checked for valid legs and metrics. Twenty seeded random graphs add topology variations, and 16 command-line tests exercise interaction. These suites passed during preparation. They provide evidence, not proof or real-world data validation.

### Basic challenge: what happens when a user types a different name?
The interface ignores case and extra whitespace. Unique partial names are accepted; ambiguous names produce choices. Spelling suggestions compare required character edits, then ask the user to select. This resolves a station identity before routing. A misspelling must not create a station or silently change the network.

### Intermediate challenge: why can a logically correct result mislead a passenger?
The algorithms trust the supplied edges. A compressed connection counts as one hop here, even if several physical stops are omitted. A correct sum of estimated times is still an estimate. Practical navigation needs verified station-by-station topology, service labels, fare rules and treatment of waiting or schedules. This project demonstrates routing on stored sample data.

### Deeper challenge: would changing the weight solve every new requirement?
Additive, non-negative travel times can become Dijkstra's cost. Waiting that depends on departure time needs a richer model. Transfer optimization needs the incoming line in the state. Minimum hops followed by minimum distance requires comparing both costs in that order. These are possible extensions, not existing features. First define what makes one entire journey better.

### Scaling challenge: what should improve before adding more algorithms?
Larger networks expose copying, string lookups and repeated-query costs. Integer IDs and indexed adjacency reduce lookup overhead; a shared immutable network reduces duplication if ownership is clear. Precomputation can trade storage and update cost for faster queries. A* needs a justified lower bound on remaining cost; this model has no coordinates for a geographic estimate. No change is best for every workload.

### Build an explanation you can reconstruct
Begin with the passenger's objective, describe the graph, justify the algorithm's ordering rule, state its assumptions, then explain reconstruction and growth of work. Rehearse by changing the small graph: make the direct edge cheaper, reverse the neighbor order, disconnect E or set the source equal to the destination. Predict which guarantees survive before checking the result. If you can explain those changes, you understand more than a memorized route.

### Source trail and scope of this guide
Based on the current project: include/Graph.h and src/Graph.cpp establish the model; src/RoutePlanner.cpp supplies all three searches and journey calculations; src/MetroData.cpp supplies sample values; src/MetroSystem.cpp and src/main.cpp establish application flow. tests/test_routes.cpp, tests/test_regressions.cpp and tests/test_cli.py supply verification. The eight-page focus is graph-search reasoning. Detailed C++ syntax, building instructions, a full transit-data audit and unrelated algorithms are intentionally outside this guide.
