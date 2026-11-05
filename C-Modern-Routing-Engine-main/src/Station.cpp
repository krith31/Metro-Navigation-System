#include "Station.h"
#include <algorithm>
#include <sstream>
#include <stdexcept>

Station::Station() : isInterchangeStation(false) {}

Station::Station(string stationName, string lineName)
    : name(stationName), isInterchangeStation(false) {
    if (name.empty() || name.find_first_not_of(" \t\r\n") == string::npos) {
        throw invalid_argument("A station must have a non-empty name.");
    }
    addLine(lineName);
}

string Station::getName() const { return name; }
vector<string> Station::getLines() const { return lines; }
bool Station::isInterchange() const { return isInterchangeStation; }

void Station::addLine(string lineName) {
    if (lineName.empty() || lineName.find_first_not_of(" \t\r\n") == string::npos) {
        throw invalid_argument("A metro line must have a non-empty name.");
    }
    if (find(lines.begin(), lines.end(), lineName) == lines.end()) {
        lines.push_back(lineName);
    }
    isInterchangeStation = lines.size() > 1;
}

bool Station::operator==(const Station& other) const { return name == other.name; }
bool Station::operator!=(const Station& other) const { return !(*this == other); }

string Station::toString() const {
    ostringstream out;
    out << name << " [";
    for (size_t i = 0; i < lines.size(); ++i) {
        if (i != 0) out << ", ";
        out << lines[i];
    }
    out << "]";
    if (isInterchangeStation) out << " (interchange)";
    return out.str();
}
