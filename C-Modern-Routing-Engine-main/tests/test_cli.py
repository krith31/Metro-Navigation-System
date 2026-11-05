"""Black-box tests of the compiled interactive application; standard library only."""
from pathlib import Path
import subprocess
import sys
import unittest


APPLICATION = Path(sys.argv.pop(1) if len(sys.argv) > 1 else "metro_app.exe").resolve()


def run_app(user_input):
    result = subprocess.run(
        [str(APPLICATION)], input=user_input, text=True, capture_output=True, timeout=10
    )
    if result.returncode != 0:
        raise AssertionError(f"Application failed ({result.returncode}): {result.stderr}")
    return result.stdout


class CommandLineTests(unittest.TestCase):
    def test_exit(self):
        self.assertIn("Goodbye!", run_app("0\n"))

    def test_eof_at_menu(self):
        self.assertIn("Input closed", run_app(""))

    def test_eof_during_route_input(self):
        self.assertIn("Input closed", run_app("3\nRajiv Chowk\n"))

    def test_invalid_menu_input(self):
        output = run_app("abc\n3abc\n99\n\n7\n0\n")
        self.assertEqual(output.count("Please enter a menu number"), 4)
        self.assertIn("Stations (V): 40", output)

    def test_network_statistics(self):
        output = run_app("7\n0\n")
        for value in ("Stations (V): 40", "Connections (E): 41", "Metro lines: 5", "Interchange stations: 5"):
            self.assertIn(value, output)

    def test_station_listing(self):
        output = run_app("1\n0\n")
        self.assertIn("Rajiv Chowk [Yellow, Blue] (interchange)", output)
        self.assertIn("Samaypur Badli [Yellow]", output)

    def test_map_and_adjacency(self):
        output = run_app("2\n8\n0\n")
        for line in ("Yellow:", "Blue:", "Red:", "Green:", "Violet:"):
            self.assertIn(line, output)
        self.assertIn("New Delhi (1.1 km, 2 min)", output)

    def test_case_and_whitespace_normalization(self):
        output = run_app("3\n  rAJIv   cHOwk  \nNEW DELHI\n0\n")
        self.assertIn("Route: Rajiv Chowk -> New Delhi", output)
        self.assertIn("Distance: 1.10 km", output)
        self.assertIn("Line changes: None", output)

    def test_unique_partial_name(self):
        output = run_app("3\nSamaypur\nDwarka Sector 21\n0\n")
        self.assertIn("Selected: Samaypur Badli", output)
        self.assertIn("Line changes: Rajiv Chowk", output)

    def test_ambiguous_partial_name(self):
        output = run_app("4\nrohini\n1\nNew Delhi\n0\n")
        self.assertIn("Matching stations / suggestions", output)
        self.assertIn("Selected: Rohini East", output)
        self.assertIn("Algorithm: BFS", output)

    def test_typo_suggestion(self):
        output = run_app("3\nRajv Chowk\n1\nNew Delhi\n0\n")
        self.assertIn("1. Rajiv Chowk", output)
        self.assertIn("Route: Rajiv Chowk -> New Delhi", output)

    def test_unknown_station_and_cancel(self):
        output = run_app("3\nzzzzzzzzzzzzzz\n:cancel\n7\n0\n")
        self.assertIn("Station not found", output)
        self.assertNotIn("Algorithm:", output)
        self.assertIn("Stations (V): 40", output)

    def test_empty_station_input_can_recover(self):
        output = run_app("3\n\nNew Delhi\nRajiv Chowk\n0\n")
        self.assertIn("Please enter a station name", output)
        self.assertIn("Route: New Delhi -> Rajiv Chowk", output)

    def test_all_routing_menu_options(self):
        for option, algorithm in ((3, "Dijkstra"), (4, "BFS"), (5, "DFS")):
            with self.subTest(algorithm=algorithm):
                output = run_app(f"{option}\nNew Delhi\nDwarka\n0\n")
                self.assertIn(f"Algorithm: {algorithm}", output)
                self.assertNotIn("No route found", output)

    def test_algorithm_comparison(self):
        output = run_app("6\nSamaypur Badli\nDwarka\n0\n")
        self.assertIn("Route comparison:", output)
        for algorithm in ("Dijkstra", "BFS", "DFS"):
            self.assertIn(f"Algorithm: {algorithm}", output)

    def test_same_station_has_zero_fare(self):
        output = run_app("3\nNew Delhi\nNew Delhi\n0\n")
        self.assertIn("Stops (connections travelled): 0", output)
        self.assertIn("Estimated fare: INR 0.00", output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
