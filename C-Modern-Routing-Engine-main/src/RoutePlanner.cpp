#include "RoutePlanner.h"
#include <algorithm>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <queue>
#include <stack>
#include <stdexcept>
#include <unordered_map>
#include <unordered_set>
#include <utility>

namespace {
vector<string> reconstructPath(const unordered_map<string, string>& parent,
                               const string& source, const string& destination) {
    vector<string> path;
    string current = destination;
    while (current != source) {
        path.push_back(current);
        const auto entry = parent.find(current);
        if (entry == parent.end()) return {};
        current = entry->second;
    }
    path.push_back(source);
    reverse(path.begin(), path.end());
    return path;
}

const Edge& findConnection(const Graph& graph, const string& from, const string& to) {
    for (const Edge& edge : graph.getNeighbors(from)) {
        if (edge.destination == to) return edge;
    }
    throw logic_error("Route contains stations without a connecting edge.");
}
} // namespace

RoutePlanner::RoutePlanner(Graph g) : graph(move(g)) {}

RouteResult RoutePlanner::dijkstra(string source, string destination) const {
    const string algorithm = "Dijkstra";
    if (!graph.hasStation(source) || !graph.hasStation(destination)) {
        return buildResult({}, algorithm);
    }

    unordered_map<string, double> distance;
    unordered_map<string, string> parent;
    for (const string& name : graph.getAllStationNames()) {
        distance[name] = numeric_limits<double>::infinity();
    }
    // greater<> makes the smallest distance come out first.
    using Entry = pair<double, string>;
    priority_queue<Entry, vector<Entry>, greater<Entry>> pending;
    distance[source] = 0;
    pending.emplace(0, source);

    while (!pending.empty()) {
        const auto current = pending.top();
        pending.pop();
        const double currentDistance = current.first;
        const string& station = current.second;
        if (currentDistance > distance.at(station)) continue; // Stale heap entry.
        if (station == destination) {
            return buildResult(reconstructPath(parent, source, destination), algorithm);
        }
        for (const Edge& edge : graph.getNeighbors(station)) {
            const double candidate = currentDistance + edge.distance;
            if (candidate < distance.at(edge.destination)) {
                distance[edge.destination] = candidate;
                parent[edge.destination] = station;
                pending.emplace(candidate, edge.destination);
            }
        }
    }
    return buildResult({}, algorithm);
}

RouteResult RoutePlanner::bfs(string source, string destination) const {
    const string algorithm = "BFS";
    if (!graph.hasStation(source) || !graph.hasStation(destination)) {
        return buildResult({}, algorithm);
    }
    queue<string> pending;
    unordered_set<string> visited{source};
    unordered_map<string, string> parent;
    pending.push(source);

    while (!pending.empty()) {
        const string station = pending.front();
        pending.pop();
        if (station == destination) {
            return buildResult(reconstructPath(parent, source, destination), algorithm);
        }
        for (const Edge& edge : graph.getNeighbors(station)) {
            if (visited.insert(edge.destination).second) {
                parent[edge.destination] = station;
                pending.push(edge.destination);
            }
        }
    }
    return buildResult({}, algorithm);
}

RouteResult RoutePlanner::dfs(string source, string destination) const {
    const string algorithm = "DFS";
    if (!graph.hasStation(source) || !graph.hasStation(destination)) {
        return buildResult({}, algorithm);
    }
    // Each frame remembers which neighbor to explore next, just like recursion.
    struct Frame {
        string station;
        const vector<Edge>* neighbors;
        size_t next;
    };
    stack<Frame> pending;
    unordered_set<string> visited{source};
    unordered_map<string, string> parent;
    pending.push({source, &graph.getNeighbors(source), 0});

    while (!pending.empty()) {
        const string station = pending.top().station;
        if (station == destination) {
            return buildResult(reconstructPath(parent, source, destination), algorithm);
        }
        const auto& neighbors = *pending.top().neighbors;
        size_t& next = pending.top().next;
        if (next == neighbors.size()) {
            pending.pop();
            continue;
        }
        const string neighbor = neighbors[next++].destination;
        if (visited.insert(neighbor).second) {
            parent[neighbor] = station;
            pending.push({neighbor, &graph.getNeighbors(neighbor), 0});
        }
    }
    return buildResult({}, algorithm);
}

double RoutePlanner::calculateFare(double distance) const {
    // Teaching-project slabs, not a current official fare quotation.
    if (distance == 0) return 0;
    // A tiny tolerance avoids promoting an exact boundary due to sum rounding.
    constexpr double epsilon = 1e-9;
    if (distance <= 2 + epsilon) return 10;
    if (distance <= 5 + epsilon) return 20;
    if (distance <= 12 + epsilon) return 30;
    if (distance <= 21 + epsilon) return 40;
    if (distance <= 32 + epsilon) return 50;
    return 60;
}

double RoutePlanner::calculatePathDistance(const vector<string>& path) const {
    double distance = 0;
    for (size_t i = 1; i < path.size(); ++i) {
        distance += findConnection(graph, path[i - 1], path[i]).distance;
    }
    return distance;
}

int RoutePlanner::calculatePathTime(const vector<string>& path) const {
    long long time = 0;
    for (size_t i = 1; i < path.size(); ++i) {
        time += findConnection(graph, path[i - 1], path[i]).time;
    }
    if (time > numeric_limits<int>::max()) throw overflow_error("Route time is too large.");
    return static_cast<int>(time);
}

vector<string> RoutePlanner::detectInterchanges(const vector<string>& path) const {
    vector<string> transfers;
    vector<string> possibleLines;
    for (size_t i = 1; i < path.size(); ++i) {
        const auto fromLines = graph.getStation(path[i - 1]).getLines();
        const auto toLines = graph.getStation(path[i]).getLines();
        vector<string> segmentLines;
        for (const string& line : fromLines) {
            if (find(toLines.begin(), toLines.end(), line) != toLines.end()) {
                segmentLines.push_back(line);
            }
        }
        if (possibleLines.empty() || segmentLines.empty()) {
            // Generic test graphs may connect stations with no shared line.
            // With no line metadata for that segment, do not invent a transfer.
            possibleLines = segmentLines;
            continue;
        }
        vector<string> continuingLines;
        for (const string& line : possibleLines) {
            if (find(segmentLines.begin(), segmentLines.end(), line) != segmentLines.end()) {
                continuingLines.push_back(line);
            }
        }
        if (continuingLines.empty()) {
            transfers.push_back(path[i - 1]);
            possibleLines = segmentLines;
        } else {
            // Passing an interchange while remaining on one line is not a transfer.
            possibleLines = continuingLines;
        }
    }
    return transfers;
}

RouteResult RoutePlanner::buildResult(const vector<string>& path, string algoName) const {
    RouteResult result;
    result.algorithm = algoName;
    if (path.empty()) return result;
    result.path = path;
    result.totalDistance = calculatePathDistance(path);
    result.totalTime = calculatePathTime(path);
    result.totalStops = static_cast<int>(path.size()) - 1;
    result.fare = calculateFare(result.totalDistance);
    result.interchanges = detectInterchanges(path);
    result.found = true;
    return result;
}

void RoutePlanner::displayRoute(const RouteResult& result) const {
    cout << "\nAlgorithm: " << result.algorithm << '\n';
    if (!result.found) {
        cout << "No route found. Check the station names and network connections.\n";
        return;
    }
    cout << "Route: ";
    for (size_t i = 0; i < result.path.size(); ++i) {
        if (i != 0) cout << " -> ";
        cout << result.path[i];
    }
    const auto flags = cout.flags();
    const auto precision = cout.precision();
    cout << fixed << setprecision(2)
         << "\nDistance: " << result.totalDistance << " km"
         << "\nEstimated travel time: " << result.totalTime << " min"
         << "\nStops (connections travelled): " << result.totalStops
         << "\nEstimated fare: INR " << result.fare << " (demo slabs)"
         << "\nLine changes: ";
    if (result.interchanges.empty()) cout << "None";
    for (size_t i = 0; i < result.interchanges.size(); ++i) {
        if (i != 0) cout << ", ";
        cout << result.interchanges[i];
    }
    cout << '\n';
    cout.flags(flags);
    cout.precision(precision);
}

void RoutePlanner::compareRoutes(string source, string destination) const {
    const vector<RouteResult> results = {
        dijkstra(source, destination), bfs(source, destination), dfs(source, destination)
    };
    cout << "\nRoute comparison: " << source << " -> " << destination << '\n';
    const auto flags = cout.flags();
    const auto precision = cout.precision();
    cout << left << setw(14) << "Algorithm" << setw(14) << "Distance/km"
         << setw(12) << "Time/min" << setw(10) << "Stops" << "Fare/INR\n";
    cout << fixed << setprecision(2);
    for (const RouteResult& result : results) {
        cout << left << setw(14) << result.algorithm;
        if (!result.found) {
            cout << "No route found\n";
            continue;
        }
        cout << setw(14) << result.totalDistance << setw(12) << result.totalTime
             << setw(10) << result.totalStops << result.fare << '\n';
    }
    cout.flags(flags);
    cout.precision(precision);
    for (const RouteResult& result : results) displayRoute(result);
    cout << "\nDijkstra minimizes distance; BFS minimizes hops; DFS finds a path.\n";
}
