#include "MetroData.h"
#include "RoutePlanner.h"
#include <algorithm>
#include <cmath>
#include <functional>
#include <iostream>
#include <limits>
#include <random>
#include <set>
#include <stdexcept>

namespace {
void require(bool condition, const string& message) {
    if (!condition) throw runtime_error(message);
}

template <typename Exception, typename Function>
void requireThrows(Function action) {
    try { action(); }
    catch (const Exception&) { return; }
    throw runtime_error("Expected exception was not thrown.");
}

Graph chain() {
    Graph graph;
    for (const string name : {"A", "B", "C"}) graph.addStation(Station(name, "Yellow"));
    graph.addEdge("A", "B", 2, 3);
    graph.addEdge("B", "C", 3, 4);
    return graph;
}

void validatePath(const Graph& graph, const RouteResult& result,
                  const string& source, const string& destination) {
    require(result.found && !result.path.empty(), "Route must exist.");
    require(result.path.front() == source && result.path.back() == destination, "Wrong endpoints.");
    require(result.totalStops == static_cast<int>(result.path.size()) - 1, "Wrong hop count.");
    require(set<string>(result.path.begin(), result.path.end()).size() == result.path.size(),
            "Route contains a cycle.");
    double distance = 0;
    int time = 0;
    for (size_t i = 1; i < result.path.size(); ++i) {
        bool connected = false;
        for (const Edge& edge : graph.getNeighbors(result.path[i - 1])) {
            if (edge.destination == result.path[i]) {
                connected = true;
                distance += edge.distance;
                time += edge.time;
                break;
            }
        }
        require(connected, "Route includes an edge that does not exist.");
    }
    require(abs(result.totalDistance - distance) < 1e-8, "Incorrect route distance.");
    require(result.totalTime == time, "Incorrect route time.");
}

void checkAgainstReference(const Graph& graph) {
    const auto names = graph.getAllStationNames();
    const size_t count = names.size();
    const double infinity = numeric_limits<double>::infinity();
    vector<vector<double>> distances(count, vector<double>(count, infinity));
    vector<vector<int>> hops(count, vector<int>(count, 1000000));
    for (size_t i = 0; i < count; ++i) {
        distances[i][i] = 0;
        hops[i][i] = 0;
        for (const Edge& edge : graph.getNeighbors(names[i])) {
            const size_t j = static_cast<size_t>(find(names.begin(), names.end(), edge.destination) - names.begin());
            distances[i][j] = edge.distance;
            hops[i][j] = 1;
        }
    }
    // Independent all-pairs Floyd-Warshall oracle for weighted and hop costs.
    for (size_t k = 0; k < count; ++k) {
        for (size_t i = 0; i < count; ++i) {
            for (size_t j = 0; j < count; ++j) {
                distances[i][j] = min(distances[i][j], distances[i][k] + distances[k][j]);
                hops[i][j] = min(hops[i][j], hops[i][k] + hops[k][j]);
            }
        }
    }
    const RoutePlanner planner(graph);
    for (size_t i = 0; i < count; ++i) {
        for (size_t j = 0; j < count; ++j) {
            const auto shortest = planner.dijkstra(names[i], names[j]);
            const auto minimum = planner.bfs(names[i], names[j]);
            const auto explored = planner.dfs(names[i], names[j]);
            const bool reachable = isfinite(distances[i][j]);
            require(shortest.found == reachable && minimum.found == reachable && explored.found == reachable,
                    "Reachability differs from independent reference.");
            if (!reachable) continue;
            validatePath(graph, shortest, names[i], names[j]);
            validatePath(graph, minimum, names[i], names[j]);
            validatePath(graph, explored, names[i], names[j]);
            require(abs(shortest.totalDistance - distances[i][j]) < 1e-8,
                    "Dijkstra differs from independent shortest distance.");
            require(minimum.totalStops == hops[i][j], "BFS differs from independent minimum hop count.");
        }
    }
}
} // namespace

int main() {
    const vector<pair<string, function<void()>>> tests = {
        {"Station defaults, equality and duplicate lines", [] {
            Station empty;
            require(empty.getName().empty() && empty.getLines().empty() && !empty.isInterchange(), "Bad defaults.");
            Station station("A", "Yellow");
            station.addLine("Yellow");
            require(station.getLines().size() == 1 && !station.isInterchange(), "Duplicate line changed station.");
            station.addLine("Blue");
            require(station.isInterchange() && station == Station("A", "Red") && station != Station("B", "Red"),
                    "Station identity or interchange mismatch.");
            require(station.toString().find("Blue") != string::npos, "Missing station display data.");
        }},
        {"Invalid station metadata", [] {
            requireThrows<invalid_argument>([] { Station("", "Yellow"); });
            requireThrows<invalid_argument>([] { Station("  ", "Yellow"); });
            requireThrows<invalid_argument>([] { Station("A", ""); });
            Graph graph;
            requireThrows<invalid_argument>([&] { graph.addStation(Station()); });
        }},
        {"Station merge preserves existing connections", [] {
            Graph graph = chain();
            graph.addStation(Station("B", "Blue"));
            graph.addStation(Station("B", "Blue"));
            require(graph.getStationCount() == 3 && graph.getEdgeCount() == 2, "Merge changed counts.");
            require(graph.getStation("B").getLines().size() == 2 && graph.getNeighbors("B").size() == 2,
                    "Merge lost metadata or edges.");
            require(graph.getStationsByLine("Blue") == vector<string>{"B"}, "Line filter failed.");
        }},
        {"Unknown lookups do not mutate the graph", [] {
            Graph graph = chain();
            require(!graph.hasStation("Missing") && graph.getNeighbors("Missing").empty(), "Unknown lookup failed.");
            requireThrows<out_of_range>([&] { graph.getStation("Missing"); });
            require(graph.getStationCount() == 3 && graph.getEdgeCount() == 2, "Lookup inserted a station.");
        }},
        {"Repeated edges update both directions", [] {
            Graph graph = chain();
            graph.addEdge("B", "A", 1.5, 2);
            require(graph.getEdgeCount() == 2 && graph.getNeighbors("A").size() == 1, "Duplicate connection counted twice.");
            RoutePlanner planner(graph);
            require(planner.dijkstra("A", "B").totalDistance == 1.5 &&
                    planner.dijkstra("B", "A").totalTime == 2, "Edge update was not symmetric.");
        }},
        {"Invalid connections leave graph unchanged", [] {
            Graph graph = chain();
            requireThrows<invalid_argument>([&] { graph.addEdge("A", "Missing", 1, 1); });
            requireThrows<invalid_argument>([&] { graph.addEdge("A", "A", 1, 1); });
            requireThrows<invalid_argument>([&] { graph.addEdge("A", "C", -1, 1); });
            requireThrows<invalid_argument>([&] { graph.addEdge("A", "C", 1, -1); });
            requireThrows<invalid_argument>([&] { graph.addEdge("A", "C", numeric_limits<double>::infinity(), 1); });
            requireThrows<invalid_argument>([&] { graph.addEdge("A", "C", numeric_limits<double>::quiet_NaN(), 1); });
            require(graph.getEdgeCount() == 2 && graph.getNeighbors("A").size() == 1, "Rejected edge mutated graph.");
        }},
        {"Disconnected and invalid requests for all algorithms", [] {
            Graph graph = chain();
            graph.addStation(Station("D", "Red"));
            RoutePlanner planner(graph);
            for (const auto& endpoints : vector<pair<string, string>>{{"A", "D"}, {"Missing", "A"}, {"A", "Missing"}, {"Missing", "Missing"}}) {
                for (const auto& result : {planner.dijkstra(endpoints.first, endpoints.second),
                                          planner.bfs(endpoints.first, endpoints.second),
                                          planner.dfs(endpoints.first, endpoints.second)}) {
                    require(!result.found && result.path.empty() && result.totalStops == 0 && result.fare == 0,
                            "Unreachable request returned a route.");
                }
            }
        }},
        {"Same station for all algorithms", [] {
            RoutePlanner planner(chain());
            for (const auto& result : {planner.dijkstra("A", "A"), planner.bfs("A", "A"), planner.dfs("A", "A")}) {
                require(result.found && result.path == vector<string>{"A"} && result.totalDistance == 0 &&
                        result.totalTime == 0 && result.totalStops == 0 && result.fare == 0 && result.interchanges.empty(),
                        "Same-station journey must have zero travel and fare.");
            }
        }},
        {"Dijkstra improves an earlier tentative route", [] {
            Graph graph = chain();
            graph.addStation(Station("D", "Yellow"));
            graph.addEdge("A", "B", 10, 10);
            graph.addEdge("A", "C", 1, 1);
            graph.addEdge("C", "B", 1, 1);
            graph.addEdge("B", "D", 1, 1);
            graph.addEdge("C", "D", 100, 100);
            const auto result = RoutePlanner(graph).dijkstra("A", "D");
            require(result.path == vector<string>({"A", "C", "B", "D"}) && result.totalDistance == 3,
                    "Dijkstra did not relax an improved route.");
        }},
        {"Zero weights and cycles", [] {
            Graph graph = chain();
            graph.addEdge("A", "B", 0, 0);
            graph.addEdge("B", "C", 0, 0);
            graph.addEdge("A", "C", 1, 1);
            checkAgainstReference(graph);
        }},
        {"Every fare boundary and immediately above it", [] {
            const vector<pair<double, double>> cases = {
                {0, 0}, {0.1, 10}, {2, 10}, {2.000001, 20}, {5, 20}, {5.000001, 30},
                {12, 30}, {12.000001, 40}, {21, 40}, {21.000001, 50}, {32, 50}, {32.000001, 60}, {100, 60}
            };
            for (const auto& item : cases) {
                Graph graph;
                graph.addStation(Station("A", "Yellow"));
                graph.addStation(Station("B", "Yellow"));
                graph.addEdge("A", "B", item.first, 1);
                require(RoutePlanner(graph).dijkstra("A", "B").fare == item.second, "Wrong fare slab.");
            }
        }},
        {"Passing or starting at an interchange is not a line change", [] {
            Graph graph = chain();
            graph.addStation(Station("B", "Blue"));
            RoutePlanner planner(graph);
            require(planner.dijkstra("A", "C").interchanges.empty(), "Passing interchange incorrectly counted.");
            require(planner.dijkstra("B", "C").interchanges.empty(), "Starting interchange incorrectly counted.");
            require(planner.dijkstra("A", "B").interchanges.empty(), "Ending interchange incorrectly counted.");
        }},
        {"Actual line changes in both directions", [] {
            Graph graph;
            graph.addStation(Station("A", "Yellow"));
            graph.addStation(Station("B", "Yellow"));
            graph.addStation(Station("B", "Blue"));
            graph.addStation(Station("C", "Blue"));
            graph.addStation(Station("C", "Red"));
            graph.addStation(Station("D", "Red"));
            graph.addEdge("A", "B", 1, 2);
            graph.addEdge("B", "C", 1, 2);
            graph.addEdge("C", "D", 1, 2);
            RoutePlanner planner(graph);
            require(planner.dijkstra("A", "D").interchanges == vector<string>({"B", "C"}), "Missing forward transfers.");
            require(planner.dijkstra("D", "A").interchanges == vector<string>({"C", "B"}), "Missing reverse transfers.");
        }},
        {"Shared lines avoid unnecessary transfers", [] {
            Graph graph = chain();
            for (const string name : {"A", "B", "C"}) graph.addStation(Station(name, "Blue"));
            graph.addStation(Station("D", "Blue"));
            graph.addEdge("C", "D", 1, 1);
            require(RoutePlanner(graph).dijkstra("A", "D").interchanges.empty(), "Invented a transfer on shared track.");
        }},
        {"Planner stores an independent network snapshot", [] {
            Graph graph = chain();
            RoutePlanner before(graph);
            graph.addEdge("A", "C", 1, 1);
            RoutePlanner after(graph);
            require(before.dijkstra("A", "C").totalDistance == 5 && after.dijkstra("A", "C").totalDistance == 1,
                    "Planner snapshot behavior changed.");
        }},
        {"Route time overflow is detected", [] {
            Graph graph = chain();
            graph.addEdge("A", "B", 1, numeric_limits<int>::max());
            requireThrows<overflow_error>([&] { RoutePlanner(graph).dijkstra("A", "C"); });
        }},
        {"Bundled network counts, lines and symmetry", [] {
            const Graph graph = buildMetroNetwork();
            require(graph.getStationCount() == 40 && graph.getEdgeCount() == 41, "Wrong bundled network size.");
            set<string> lines;
            set<string> interchanges;
            int entries = 0;
            for (const string& name : graph.getAllStationNames()) {
                const auto station = graph.getStation(name);
                for (const string& line : station.getLines()) lines.insert(line);
                if (station.isInterchange()) interchanges.insert(name);
                for (const Edge& edge : graph.getNeighbors(name)) {
                    ++entries;
                    bool reverse = false;
                    for (const Edge& other : graph.getNeighbors(edge.destination)) {
                        if (other.destination == name && other.distance == edge.distance && other.time == edge.time) reverse = true;
                    }
                    require(reverse, "Bundled connection is not bidirectional.");
                }
            }
            require(lines.size() == 5 && entries == 82, "Wrong line or adjacency count.");
            require(interchanges == set<string>({"Kashmere Gate", "Rajiv Chowk", "Central Secretariat", "Mandi House", "Inderlok"}),
                    "Wrong interchange stations.");
        }},
        {"All 1600 station pairs match independent reference", [] {
            checkAgainstReference(buildMetroNetwork());
        }},
        {"Seeded random graphs match independent reference", [] {
            mt19937 random(42);
            for (int trial = 0; trial < 20; ++trial) {
                Graph graph;
                const int count = 2 + static_cast<int>(random() % 9);
                for (int i = 0; i < count; ++i) graph.addStation(Station(to_string(i), "Test"));
                for (int i = 0; i < count; ++i) {
                    for (int j = i + 1; j < count; ++j) {
                        if (random() % 3 == 0) graph.addEdge(to_string(i), to_string(j), (random() % 100) / 10.0, random() % 20);
                    }
                }
                checkAgainstReference(graph);
            }
        }}
    };

    int failures = 0;
    for (const auto& test : tests) {
        try {
            test.second();
            cout << "[PASS] " << test.first << '\n';
        } catch (const exception& error) {
            ++failures;
            cerr << "[FAIL] " << test.first << ": " << error.what() << '\n';
        }
    }
    cout << tests.size() - failures << '/' << tests.size() << " regression groups passed.\n";
    return failures == 0 ? 0 : 1;
}
