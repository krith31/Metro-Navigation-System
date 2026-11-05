#include "Graph.h"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <stdexcept>

Graph::Graph() : edgeCount(0) {}

void Graph::addStation(Station station) {
    const string name = station.getName();
    if (name.empty()) throw invalid_argument("Cannot add an unnamed station.");

    auto existing = stations.find(name);
    if (existing == stations.end()) {
        stations.emplace(name, station);
        adjList.emplace(name, vector<Edge>{});
    } else {
        // Registering a station on a second line merges its metadata.
        for (const string& line : station.getLines()) existing->second.addLine(line);
    }
}

void Graph::addEdge(string from, string to, double distance, int time) {
    if (!hasStation(from) || !hasStation(to)) {
        throw invalid_argument("Both stations must exist before adding a connection.");
    }
    if (from == to) throw invalid_argument("A station cannot connect to itself.");
    if (!isfinite(distance) || distance < 0 || time < 0) {
        throw invalid_argument("Distance and time must be finite and non-negative.");
    }

    auto& forward = adjList.at(from);
    auto existing = find_if(forward.begin(), forward.end(), [&](const Edge& edge) {
        return edge.destination == to;
    });
    if (existing != forward.end()) {
        // This is a simple graph: adding the pair again updates both directions.
        existing->distance = distance;
        existing->time = time;
        for (Edge& edge : adjList.at(to)) {
            if (edge.destination == from) {
                edge.distance = distance;
                edge.time = time;
                break;
            }
        }
        return;
    }
    forward.emplace_back(to, distance, time);
    adjList.at(to).emplace_back(from, distance, time);
    ++edgeCount; // Count one undirected connection, not two adjacency entries.
}

bool Graph::hasStation(string name) const { return stations.find(name) != stations.end(); }

Station Graph::getStation(string name) const {
    if (!hasStation(name)) throw out_of_range("Unknown station: " + name);
    return stations.at(name);
}

const vector<Edge>& Graph::getNeighbors(string stationName) const {
    // Looking up a missing station must not accidentally insert it into the map.
    static const vector<Edge> empty;
    const auto entry = adjList.find(stationName);
    return entry == adjList.end() ? empty : entry->second;
}

vector<string> Graph::getAllStationNames() const {
    vector<string> names;
    for (const auto& entry : stations) names.push_back(entry.first);
    return names;
}

vector<string> Graph::getStationsByLine(string lineName) const {
    vector<string> names;
    for (const auto& entry : stations) {
        const auto lines = entry.second.getLines();
        if (find(lines.begin(), lines.end(), lineName) != lines.end()) {
            names.push_back(entry.first);
        }
    }
    return names;
}

int Graph::getStationCount() const { return static_cast<int>(stations.size()); }
int Graph::getEdgeCount() const { return edgeCount; }

void Graph::displayGraph() const {
    const auto flags = cout.flags();
    const auto precision = cout.precision();
    cout << fixed << setprecision(1);
    for (const auto& entry : adjList) {
        cout << entry.first << " -> ";
        for (size_t i = 0; i < entry.second.size(); ++i) {
            if (i != 0) cout << ", ";
            const Edge& edge = entry.second[i];
            cout << edge.destination << " (" << edge.distance << " km, "
                 << edge.time << " min)";
        }
        if (entry.second.empty()) cout << "(no connections)";
        cout << '\n';
    }
    cout.flags(flags);
    cout.precision(precision);
}
