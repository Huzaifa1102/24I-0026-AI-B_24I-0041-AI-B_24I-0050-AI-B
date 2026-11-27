"""Harness and pooling tests: quartiles, growth fits on exact power laws,
the results file, and the renumbering rules of Section 4.3."""

import os
import tempfile
import unittest

from src import bench, pooling, routing


class FakeCase:
    def __init__(self, tables):
        self.tables = tables

    def table(self, name):
        return self.tables.get(name, [])


class Harness(unittest.TestCase):
    def test_quartiles(self):
        self.assertEqual(bench.quartiles([5, 1, 3, 2, 4]), (2, 3, 4))

    def test_power_fit_recovers_the_exponent(self):
        sizes = [100, 200, 400, 800, 1600]
        fit = bench.fit_power(sizes, [3e-6 * n ** 2 for n in sizes])
        self.assertAlmostEqual(fit["slope"], 2.0, places=6)
        self.assertAlmostEqual(fit["r2"], 1.0, places=6)

    def test_exponential_fit_recovers_the_base(self):
        sizes = [10, 12, 14, 16, 18]
        fit = bench.fit_exponential(sizes, [1e-6 * 2 ** n for n in sizes])
        self.assertAlmostEqual(fit["base"], 2.0, places=6)

    def test_measure_and_results_file(self):
        def run(ops):
            ops["cells"] += 10
            return sum(range(1000))

        row = bench.measure(run, ops_key="cells")
        self.assertEqual((row["status"], row["ops"]), ("OK", 10))
        self.assertGreaterEqual(row["time_s"], 0)
        failing = bench.measure(lambda ops: 1 / 0)
        self.assertEqual(failing["status"], "FAIL")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "results.csv")
            bench.write_results(path, [dict(row, module="A")])
            bench.write_results(path, [dict(row, module="B")])
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
        self.assertEqual(lines[0].split(","), bench.COLUMNS)
        self.assertEqual(len(lines), 3)


class Pooling(unittest.TestCase):
    def test_windows_shift_by_a_day_and_renumber(self):
        a = FakeCase({"windows": [(1, 0, 10, 5)]})
        b = FakeCase({"windows": [(1, 5, 20, 7), (2, 30, 40, 1)]})
        self.assertEqual(pooling.pool_windows([a, b]),
                         [(1, 0, 10, 5), (2, 1445, 1460, 7), (3, 1470, 1480, 1)])

    def test_alarm_ticks_continue_after_the_previous_case(self):
        a = FakeCase({"incidents": [(1, 0, 3), (2, 4, 5)]})
        b = FakeCase({"incidents": [(1, 0, 9)]})
        self.assertEqual(pooling.pool_alarms([a, b]), [(1, 0, 3), (2, 4, 5), (3, 5, 9)])

    def test_crates_are_appended_and_renumbered(self):
        a = FakeCase({"crates": [(1, 0, 5, 10, 0, 1)]})
        b = FakeCase({"crates": [(1, 2, 7, 30, 0, 2)]})
        self.assertEqual(pooling.pool_crates([a, b]), [(1, 5, 10), (2, 7, 30)])

    def test_synthetic_graph_is_connected_and_reproducible(self):
        locations, roads = pooling.synthetic_graph(500, 1.0)
        self.assertEqual((locations, roads), pooling.synthetic_graph(500, 1.0))
        reachable = routing.plan(locations, roads, 0, 499)["reachable"]
        self.assertEqual(len(reachable), 500)
        self.assertEqual(len(roads), 499 + 500)


if __name__ == "__main__":
    unittest.main()
