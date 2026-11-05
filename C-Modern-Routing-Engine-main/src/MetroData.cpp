#include "MetroData.h"
#include <initializer_list>

namespace {
struct Segment {
    const char* from;
    const char* to;
    double distance;
    int time;
};

void addLine(Graph& graph, const string& line, initializer_list<Segment> segments) {
    for (const Segment& segment : segments) {
        graph.addStation(Station(segment.from, line));
        graph.addStation(Station(segment.to, line));
        graph.addEdge(segment.from, segment.to, segment.distance, segment.time);
    }
}
} // namespace

Graph buildMetroNetwork() {
    Graph graph;
    // Some connections combine multiple real-world stops. This intentionally
    // small dataset demonstrates routing without claiming a complete metro map.
    addLine(graph, "Yellow", {
        {"Samaypur Badli", "Rohini Sector 18-19", 0.8, 2},
        {"Rohini Sector 18-19", "Haiderpur Badli Mor", 1.3, 2},
        {"Haiderpur Badli Mor", "Jahangirpuri", 1.3, 2},
        {"Jahangirpuri", "Adarsh Nagar", 1.3, 2},
        {"Adarsh Nagar", "Azadpur", 1.5, 3},
        {"Azadpur", "Model Town", 1.4, 2},
        {"Model Town", "Vishwavidyalaya", 2.5, 4},
        {"Vishwavidyalaya", "Kashmere Gate", 3.0, 5},
        {"Kashmere Gate", "New Delhi", 3.5, 6},
        {"New Delhi", "Rajiv Chowk", 1.1, 2},
        {"Rajiv Chowk", "Patel Chowk", 1.3, 2},
        {"Patel Chowk", "Central Secretariat", 0.9, 2}
    });
    addLine(graph, "Blue", {
        {"Dwarka Sector 21", "Dwarka", 5.5, 9},
        {"Dwarka", "Janakpuri West", 6.0, 10},
        {"Janakpuri West", "Rajouri Garden", 4.5, 8},
        {"Rajouri Garden", "Kirti Nagar", 2.5, 4},
        {"Kirti Nagar", "Shadipur", 1.0, 2},
        {"Shadipur", "Patel Nagar", 1.3, 2},
        {"Patel Nagar", "Karol Bagh", 2.0, 3},
        {"Karol Bagh", "Rajiv Chowk", 3.4, 6},
        {"Rajiv Chowk", "Barakhamba Road", 0.7, 2},
        {"Barakhamba Road", "Mandi House", 1.0, 2}
    });
    addLine(graph, "Red", {
        {"Rithala", "Rohini West", 1.0, 2},
        {"Rohini West", "Rohini East", 1.3, 2},
        {"Rohini East", "Pitampura", 0.9, 2},
        {"Pitampura", "Kohat Enclave", 1.0, 2},
        {"Kohat Enclave", "Netaji Subhash Place", 1.2, 2},
        {"Netaji Subhash Place", "Keshav Puram", 1.2, 2},
        {"Keshav Puram", "Inderlok", 0.8, 2},
        {"Inderlok", "Kashmere Gate", 5.0, 8}
    });
    addLine(graph, "Green", {
        {"Inderlok", "Ashok Park Main", 1.4, 3},
        {"Ashok Park Main", "Punjabi Bagh", 1.0, 2},
        {"Punjabi Bagh", "Shivaji Park", 1.6, 3},
        {"Shivaji Park", "Madipur", 1.1, 2}
    });
    addLine(graph, "Violet", {
        {"Kashmere Gate", "Lal Qila", 1.5, 3},
        {"Lal Qila", "Jama Masjid", 0.8, 2},
        {"Jama Masjid", "Delhi Gate", 1.4, 3},
        {"Delhi Gate", "ITO", 1.3, 2},
        {"ITO", "Mandi House", 0.9, 2},
        {"Mandi House", "Janpath", 1.4, 3},
        {"Janpath", "Central Secretariat", 1.3, 2}
    });
    return graph;
}
