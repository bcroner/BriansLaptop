import copy
import csv
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import laptop_calc as lc  # noqa: E402


class Laptop(unittest.TestCase):
    def setUp(self):
        self.spec = lc.load()
        self.v = lc.values(self.spec)

    def test_every_design_rule_passes(self):
        self.assertEqual([n for n, ok, _ in lc.checks(self.spec, self.v) if not ok], [])

    def test_hand_calculations(self):
        self.assertAlmostEqual(lc.mem_bandwidth_gbs(self.v), 136.528, places=3)
        self.assertAlmostEqual(lc.mem_w(self.v, 100), 5.6)          # 800 Gbit/s x 7 pJ
        self.assertAlmostEqual(lc.link_w(self.v, 1452), 34.848)     # 11616 Gbit/s x 3 pJ
        self.assertAlmostEqual(lc.l3_w(self.v, 2.5), 1.288, places=3)

    def test_power_adds_up_and_full_load_hits_the_budget(self):
        for name in self.spec["modes"]:
            p = lc.mode_power(self.spec, self.v, name)
            self.assertAlmostEqual(p["load"], sum(p[k] for k in
                ("logic", "l3", "memory", "links", "drives", "display", "other")))
        full = lc.mode_power(self.spec, self.v, "Everything, 60 W")
        self.assertAlmostEqual(full["package"], self.v["package_sustained_w"])

    def test_fins_cannot_beat_perfect_air_heating(self):
        for flow in (1.0, 2.0, 4.0):
            ideal = 1 / (lc.AIR_RHO * lc.AIR_CP * flow / 1000)
            self.assertGreater(lc.fin_resistance(self.v, flow), ideal)

    def test_skin_heat_balance(self):
        ts = lc.skin_c(self.v, 60, 25)
        gap = lc.AIR_K / (self.v["bottom_gap_mm"] / 1000)
        self.assertAlmostEqual(gap * (60 - ts), self.v["shell_h_w_m2k"] * (ts - 25))

    def test_max_power_sits_on_a_limit(self):
        w = lc.max_package_w(self.spec, self.v, 25, 3.3)
        t = lc.thermal(self.spec, self.v, w, 25, 3.3)
        self.assertTrue(math.isclose(t["skin"], self.v["ts_max_c"], abs_tol=1e-6)
                        or math.isclose(t["junction"], self.v["tj_max_c"], abs_tol=1e-6))

    def test_burst_time_matches_step_simulation(self):
        v, flow, dt = self.v, self.v["air_flow_max_l_s"], 0.01
        r, temp, t = lc.fin_resistance(v, flow), lc.heatsink_c(v, 30, 25, flow), 0.0
        air = 25 + v["inlet_rise_k"]
        while lc.skin_c(v, temp, 25) < v["ts_max_c"]:
            temp += dt * (v["package_burst_w"] - (temp - air) / r) / v["heatsink_j_k"]
            t += dt
        self.assertAlmostEqual(t, lc.burst_seconds(self.spec, v, 30, 25, flow), delta=0.5)

    def test_rules_catch_bad_designs(self):
        def failed(edit):
            s = copy.deepcopy(self.spec)
            edit(s)
            return " ".join(n for n, ok, _ in lc.checks(s, lc.values(s)) if not ok)
        self.assertIn("overlap", failed(lambda s: s["parts"][0].update(w=130)))
        self.assertIn("airline", failed(lambda s: s["params"]["battery_wh"].update(value=120)))
        self.assertIn("lanes", failed(lambda s: s["lanes"]["links"][4].update(width=16)))
        self.assertIn("lanes", failed(lambda s: s["lanes"]["links"][-1].update(width=16)))
        self.assertIn("256 GB", failed(lambda s: s["params"]["memory_per_die_gb"].update(value=64)))
        self.assertIn("BWGFGPU dies", failed(lambda s: s["screens"][0].update(die="ARCH")))
        self.assertIn("one-pixel", failed(lambda s: s["params"]["display_hz"].update(value=165)))
        self.assertIn("underside", failed(lambda s: s["params"]["air_flow_max_l_s"].update(value=1.7)))

    def test_two_packages(self):
        for package in (1, 2):
            dies = lc.dies_in(self.spec, package)
            self.assertEqual(len(dies), 4)
            pairs = {frozenset((k["a"], k["b"])) for k in self.spec["lanes"]["links"] if k["a"] in dies and k["b"] in dies}
            self.assertEqual(len(pairs), 6, "every die links to the other three")
        one = lc.dies_in(self.spec, 1)
        self.assertEqual(sum((k["a"] in one) != (k["b"] in one) for k in self.spec["lanes"]["links"]), 1)
        self.assertEqual(lc.full_link_gbs(self.spec, self.v), 1936)      # 128 lanes: 8 x16 links x 242 GB/s
        # a die that is awake needs an awake path: package 2 is reached through the CPU die and BriansOmnibus 0
        for name, m in self.spec["modes"].items():
            if any(d in m["awake"] for d in ("OMNI0", "OMNI1", "GFX0", "GFX1")):
                self.assertTrue({"CPU", "OMNI0"} <= set(m["awake"]), name)
            if m["display"]:
                self.assertIn("GFX0", m["awake"], name)

    def test_a_screen_keeps_only_three_dies_awake(self):
        self.assertEqual(self.spec["modes"]["Web and documents"]["awake"], ["CPU", "OMNI0", "GFX0"])

    def test_the_slow_graphics_die_is_reported(self):
        self.assertIn("slow corner with regular cells", lc.open_problems(self.spec, self.v)[-1])
        self.assertIn("slow corner. A signoff", lc.open_problems(self.spec, dict(self.v, gfx_clock_mhz=573))[-1])
        self.assertIn("4K", lc.open_problems(self.spec, self.v)[0])               # fast enough, with little to spare
        self.assertEqual(lc.open_problems(self.spec, dict(self.v, gfx_clock_mhz=900)), [])

    def test_inputs_are_labelled(self):
        for key, p in self.spec["params"].items():
            self.assertIn(p["basis"], ("package-spec", "design", "cited", "assumed"), key)
            if p["basis"] == "cited":
                self.assertIn(p["source"], self.spec["sources"], key)
            if p["basis"] == "assumed":
                self.assertTrue(p["low"] < p["value"] < p["high"], key)

    def test_parts_list_matches_design(self):
        with open(ROOT / "spec" / "bom.csv", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertTrue(all(None not in r and None not in r.values() for r in rows))
        qty = {r["Item"]: int(r["Qty"]) for r in rows}
        self.assertEqual(qty["Memory module"], len(self.spec["dies"]))
        self.assertEqual(qty["Drive"], lc.drive_count(self.spec))
        self.assertEqual(qty["Screen bridge"], len(self.spec["screens"]))
        e = lc.electrical(self.spec, self.v)
        self.assertEqual(qty["Core regulators"], 4 * (e["phases"] + e["p2_phases"]))

    def test_headline_numbers_in_docs(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for mode in ("Web and documents", "3SAT solve"):
            self.assertIn(f"{lc.mode_power(self.spec, self.v, mode)['hours']:.1f} h", readme)
        self.assertIn(f"x {lc.mechanical(self.spec, self.v)['total']:.1f} mm", readme)
        board = (ROOT / "docs" / "BOARD.md").read_text(encoding="utf-8")
        used = [int(x) for x in re.findall(r"^\| B\S+(?: \d)? \|.*\| (\d+) \|$", board, re.M)]
        self.assertEqual(sorted(used), sorted(lc.lanes_used(self.spec).values()))


if __name__ == "__main__":
    unittest.main()
