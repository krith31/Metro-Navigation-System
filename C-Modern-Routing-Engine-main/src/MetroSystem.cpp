#include "MetroSystem.h"
#include "MetroData.h"
#include <algorithm>
#include <cctype>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <set>
#include <sstream>
#include <utility>

namespace {
string normalize(const string& input) {
    string result;
    bool space = false;
    for (unsigned char character : input) {
        if (isspace(character)) {
            if (!result.empty()) space = true;
        } else {
            if (space) result += ' ';
            result += static_cast<char>(tolower(character));
            space = false;
        }
    }
    return result;
}

bool parseNumber(const string& input, int& value) {
    istringstream stream(input);
    char extra;
    return (stream >> value) && !(stream >> extra);
}

size_t editDistance(const string& a, const string& b) {
    vector<size_t> previous(b.size() + 1);
    iota(previous.begin(), previous.end(), 0);
    for (size_t i = 1; i <= a.size(); ++i) {
        vector<size_t> current(b.size() + 1);
        current[0] = i;
        for (size_t j = 1; j <= b.size(); ++j) {
            current[j] = min({current[j - 1] + 1, previous[j] + 1,
                              previous[j - 1] + (a[i - 1] != b[j - 1])});
        }
        previous = move(current);
    }
    return previous.back();
}

bool onLine(const Graph& graph, const string& station, const string& line) {
    const auto lines = graph.getStation(station).getLines();
    return find(lines.begin(), lines.end(), line) != lines.end();
}
} // namespace

MetroSystem::MetroSystem() {
    loadMetroData();
    planner = make_unique<RoutePlanner>(graph);
}

MetroSystem::~MetroSystem() = default;

void MetroSystem::loadMetroData() { graph = buildMetroNetwork(); }

void MetroSystem::displayBanner() {
    cout << "\n========================================\n"
         << "  Delhi Metro Navigation System\n"
         << "========================================\n"
         << "40 stations | 5 lines | 41 connections\n"
         << "Simplified teaching network; distances, times and fares are estimates.\n";
}

void MetroSystem::displayMenu() {
    cout << "\n1. List all stations\n"
         << "2. Show metro map by line\n"
         << "3. Find shortest distance (Dijkstra)\n"
         << "4. Find minimum stops (BFS)\n"
         << "5. Explore a route (DFS)\n"
         << "6. Compare all algorithms\n"
         << "7. Show network statistics\n"
         << "8. Show adjacency list\n"
         << "0. Exit\n"
         << "Choose an option: ";
}

void MetroSystem::listAllStations() {
    cout << "\nStations (alphabetical):\n";
    int index = 1;
    for (const string& name : graph.getAllStationNames()) {
        cout << setw(2) << index++ << ". " << graph.getStation(name).toString() << '\n';
    }
}

void MetroSystem::displayMetroMap() {
    cout << "\nSimplified metro map (* = interchange station):\n";
    for (const string line : {"Yellow", "Blue", "Red", "Green", "Violet"}) {
        const auto names = graph.getStationsByLine(line);
        if (names.empty()) continue;
        string start = names.front();
        // Each line in the bundled dataset is a chain. Start at one endpoint.
        for (const string& name : names) {
            int degree = 0;
            for (const Edge& edge : graph.getNeighbors(name)) {
                if (onLine(graph, edge.destination, line)) ++degree;
            }
            if (degree == 1) {
                start = name;
                break;
            }
        }
        cout << '\n' << line << ": ";
        set<string> visited;
        string current = start;
        while (!current.empty()) {
            if (!visited.empty()) cout << " -- ";
            cout << current;
            if (graph.getStation(current).isInterchange()) cout << '*';
            visited.insert(current);
            string next;
            for (const Edge& edge : graph.getNeighbors(current)) {
                if (visited.count(edge.destination) == 0 && onLine(graph, edge.destination, line)) {
                    next = edge.destination;
                    break;
                }
            }
            current = next;
        }
        cout << '\n';
    }
}

string MetroSystem::getStationInput(string prompt) {
    vector<string> suggestions;
    const auto names = graph.getAllStationNames();
    while (true) {
        cout << prompt << " (name, or :cancel): ";
        string input;
        if (!getline(cin, input)) return "";
        const string query = normalize(input);
        if (query == ":cancel") return "";
        if (query.empty()) {
            cout << "Please enter a station name.\n";
            continue;
        }
        int selection = 0;
        if (!suggestions.empty() && parseNumber(query, selection) && selection > 0 &&
            selection <= static_cast<int>(suggestions.size())) {
            cout << "Selected: " << suggestions[selection - 1] << '\n';
            return suggestions[selection - 1];
        }
        for (const string& name : names) {
            if (normalize(name) == query) return name;
        }
        suggestions.clear();
        for (const string& name : names) {
            if (normalize(name).find(query) != string::npos) suggestions.push_back(name);
        }
        if (suggestions.size() == 1) {
            cout << "Selected: " << suggestions.front() << '\n';
            return suggestions.front();
        }
        if (suggestions.empty()) {
            vector<pair<size_t, string>> ranked;
            for (const string& name : names) {
                ranked.emplace_back(editDistance(query, normalize(name)), name);
            }
            sort(ranked.begin(), ranked.end());
            const size_t threshold = max(size_t{2}, query.size() / 3);
            for (const auto& candidate : ranked) {
                if (suggestions.size() == 3 || candidate.first > threshold) break;
                suggestions.push_back(candidate.second);
            }
        }
        if (suggestions.empty()) {
            cout << "Station not found. Use menu option 1 to see all stations.\n";
        } else {
            cout << "Matching stations / suggestions:\n";
            for (size_t i = 0; i < suggestions.size(); ++i) {
                cout << "  " << i + 1 << ". " << suggestions[i] << '\n';
            }
            cout << "Enter a suggested number or a full station name.\n";
        }
    }
}

void MetroSystem::findShortestRoute() {
    const string source = getStationInput("Starting station");
    if (source.empty()) return;
    const string destination = getStationInput("Destination station");
    if (!destination.empty()) planner->displayRoute(planner->dijkstra(source, destination));
}

void MetroSystem::findMinimumStops() {
    const string source = getStationInput("Starting station");
    if (source.empty()) return;
    const string destination = getStationInput("Destination station");
    if (!destination.empty()) planner->displayRoute(planner->bfs(source, destination));
}

void MetroSystem::exploreRoute() {
    const string source = getStationInput("Starting station");
    if (source.empty()) return;
    const string destination = getStationInput("Destination station");
    if (!destination.empty()) planner->displayRoute(planner->dfs(source, destination));
}

void MetroSystem::compareAllRoutes() {
    const string source = getStationInput("Starting station");
    if (source.empty()) return;
    const string destination = getStationInput("Destination station");
    if (!destination.empty()) planner->compareRoutes(source, destination);
}

void MetroSystem::displayNetworkStats() {
    set<string> lines;
    vector<string> interchanges;
    for (const string& name : graph.getAllStationNames()) {
        const Station station = graph.getStation(name);
        for (const string& line : station.getLines()) lines.insert(line);
        if (station.isInterchange()) interchanges.push_back(name);
    }
    cout << "\nStations (V): " << graph.getStationCount()
         << "\nConnections (E): " << graph.getEdgeCount()
         << "\nAdjacency entries (2E): " << 2 * graph.getEdgeCount()
         << "\nMetro lines: " << lines.size()
         << "\nInterchange stations: " << interchanges.size() << '\n';
    for (const string& name : interchanges) cout << "  " << name << '\n';
    cout << "Graph type: weighted, undirected, sparse\n"
         << "Adjacency storage: O(V + E)\n"
         << "Dijkstra: O((V + E) log V)\n"
         << "BFS / DFS traversal with indexed adjacency: O(V + E)\n"
         << "This implementation uses station-name maps; see PROJECT_REPORT.md for lookup costs.\n";
}

void MetroSystem::run() {
    displayBanner();
    string input;
    while (true) {
        displayMenu();
        if (!getline(cin, input)) break;
        int choice = -1;
        if (!parseNumber(input, choice)) {
            cout << "Please enter a menu number from 0 to 8.\n";
            continue;
        }
        switch (choice) {
            case 0: cout << "Goodbye!\n"; return;
            case 1: listAllStations(); break;
            case 2: displayMetroMap(); break;
            case 3: findShortestRoute(); break;
            case 4: findMinimumStops(); break;
            case 5: exploreRoute(); break;
            case 6: compareAllRoutes(); break;
            case 7: displayNetworkStats(); break;
            case 8: graph.displayGraph(); break;
            default: cout << "Please enter a menu number from 0 to 8.\n"; break;
        }
        if (!cin) break;
    }
    cout << "\nInput closed. Goodbye!\n";
}
