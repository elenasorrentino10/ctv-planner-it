"""Tests for planner.py (stdlib unittest). Run: python -m unittest discover -s tests"""

import json
import math
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import planner as P  # noqa: E402


class CoViewing(unittest.TestCase):
    def test_factor_definition(self):
        self.assertAlmostEqual(P.coviewing_factor(1_400_000, 1_000_000), 1.4)
        with self.assertRaises(ValueError):
            P.coviewing_factor(900_000, 1_000_000)

    def test_default_window_is_one_rolling_year(self):
        r = P.coviewing_rolling([1.2, 1.4, 1.6])
        self.assertEqual(r[0], None)
        self.assertAlmostEqual(r[1], 1.3)
        self.assertAlmostEqual(r[2], 1.5)

    def test_rolling_mean_4(self):
        r = P.coviewing_rolling([1.0, 2.0, 3.0, 4.0, 5.0], 4)
        self.assertEqual(r[:3], [None, None, None])
        self.assertAlmostEqual(r[3], 2.5)
        self.assertAlmostEqual(r[4], 3.5)

    def test_current_needs_enough_periods(self):
        with self.assertRaises(ValueError):
            P.coviewing_current([1.2], 2)

    def test_factor_below_one_rejected(self):
        with self.assertRaises(ValueError):
            P.coviewing_rolling([1.2, 0.9, 1.3, 1.4])

    def test_gross_contacts(self):
        self.assertAlmostEqual(P.gross_contacts(1_000_000, 1.4), 1_400_000)


class Distributions(unittest.TestCase):
    def test_poisson_reach_mean_one(self):
        # known value: 1 - e^-1 = 63.21%
        self.assertAlmostEqual(P.reach_share(1.0, "poisson"), 1 - math.exp(-1), places=12)

    def test_nbd_k1_closed_form(self):
        # with k = 1 the NBD is geometric: P(0) = 1 / (1 + m)
        self.assertAlmostEqual(P.reach_share(2.0, "nbd", 1.0), 2.0 / 3.0, places=12)

    def test_nbd_tends_to_poisson(self):
        self.assertAlmostEqual(P.reach_share(1.5, "nbd", 1e6), P.reach_share(1.5, "poisson"), places=5)

    def test_nbd_reach_below_poisson(self):
        # more concentrated exposure -> fewer people reached for the same mean
        for m in (0.3, 1.0, 3.0):
            self.assertLess(P.reach_share(m, "nbd", 0.8), P.reach_share(m, "poisson"))

    def test_pmf_sums_to_one_and_mean(self):
        for model, k in (("poisson", 1), ("nbd", 0.7), ("nbd", 3)):
            p = P.exposure_pmf(1.2, model, k, n_max=400)
            self.assertAlmostEqual(sum(p), 1.0, places=9)
            self.assertAlmostEqual(sum(n * x for n, x in enumerate(p)), 1.2, places=6)

    def test_bad_model(self):
        with self.assertRaises(ValueError):
            P.exposure_pmf(1.0, "beta")


class FrequencyCap(unittest.TestCase):
    def test_capped_mean_matches_target(self):
        m = P.solve_capped_mean(0.6, 3, "nbd", 1.0)
        self.assertAlmostEqual(P.expected_capped(m, 3, "nbd", 1.0), 0.6, places=9)

    def test_cap_raises_reach_and_lowers_frequency(self):
        pub = dict(name="X", impressions=6e6, cpm=20, coviewing_series=[1.4] * 4)
        free = P.plan_publisher(P.Publisher(**pub), 1e7, 2e7)
        capped = P.plan_publisher(P.Publisher(**pub, cap=3), 1e7, 2e7)
        self.assertGreater(capped.device_reach, free.device_reach)
        self.assertLess(capped.device_frequency, free.device_frequency)
        self.assertLessEqual(capped.device_frequency, 3)

    def test_capped_distribution_has_nothing_above_cap(self):
        p = P.capped_pmf(2.0, 3)
        self.assertEqual(len(p), 4)
        self.assertAlmostEqual(sum(p), 1.0, places=12)

    def test_impossible_cap(self):
        with self.assertRaises(ValueError):
            P.solve_capped_mean(2.0, 2)


class Costs(unittest.TestCase):
    def test_cpm_and_cpmc(self):
        cpm, cpmc = P.cpm_vs_cpmc(cost=20_000, impressions=1_000_000, contacts=1_250_000)
        self.assertAlmostEqual(cpm, 20.0)
        self.assertAlmostEqual(cpmc, 16.0)

    def test_cpmc_is_cpm_over_coviewing(self):
        r = P.plan_publisher(P.Publisher("X", 2e6, 30.0, [1.5] * 4), 1e7, 2e7)
        self.assertAlmostEqual(r.cpmc, r.cpm / 1.5)


class Duplication(unittest.TestCase):
    def test_sainsbury(self):
        self.assertAlmostEqual(P.combined_reach([0.5, 0.5]), 0.75)
        self.assertAlmostEqual(P.combined_reach([0.2]), 0.2)

    def test_combined_between_max_and_sum(self):
        res = P.campaign_from_dict(P.demo_data())
        reaches = [r["person_reach"] for r in res["publishers"]]
        t = res["total"]["person_reach"]
        self.assertGreaterEqual(t, max(reaches))
        self.assertLessEqual(t, sum(reaches))


class Demo(unittest.TestCase):
    def test_seed_is_reproducible(self):
        self.assertEqual(P.demo_data(42), P.demo_data(42))
        self.assertNotEqual(P.demo_data(42), P.demo_data(7))

    def test_data_file_matches_seed(self):
        with open(os.path.join(ROOT, "data", "demo.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), P.demo_data(42))

    def test_index_html_embeds_same_demo(self):
        with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
            html = f.read()
        m = re.search(r'<script id="demo-data" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(m)
        self.assertEqual(json.loads(m.group(1)), P.demo_data(42))


@unittest.skipIf(shutil.which("node") is None, "node not installed")
class PythonJsParity(unittest.TestCase):
    def test_same_numbers(self):
        data = P.demo_data(42)
        py = P.campaign_from_dict(data)
        script = ("const P=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d);"
                  "process.stdin.on('end',()=>console.log(JSON.stringify(P.planCampaign(JSON.parse(s)))));")
        out = subprocess.run(["node", "-e", script, os.path.join(ROOT, "planner.js")],
                             input=json.dumps(data), capture_output=True, text=True, check=True).stdout
        js = json.loads(out)
        for a, b in zip(py["publishers"], js["publishers"]):
            for key in ("coviewing", "gross_contacts", "cpm", "cpmc", "device_reach",
                        "device_frequency", "person_reach", "person_frequency"):
                self.assertAlmostEqual(a[key], b[key], places=9, msg=f"{a['name']} {key}")
            for x, y in zip(a["reach_plus"], b["reach_plus"]):
                self.assertAlmostEqual(x, y, places=9)
        for key, val in py["total"].items():
            self.assertAlmostEqual(val, js["total"][key], places=6, msg=key)


if __name__ == "__main__":
    unittest.main()
