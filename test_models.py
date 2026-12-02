from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from oasis.models import load_config, rk4_step, simulate_model


class OASISTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_config(ROOT / "config" / "oasis_config.json")

    def test_rk4_exponential_decay(self):
        y = [1.0]
        t = 0.0
        for _ in range(100):
            y = rk4_step(lambda _t, v: [-0.2 * v[0]], t, y, 0.1)
            t += 0.1
        self.assertAlmostEqual(y[0], math.exp(-0.2 * t), places=7)

    def test_all_models_run(self):
        for model in ["air", "direct_chip", "hybrid"]:
            rows, summary = simulate_model(self.config, model)
            self.assertGreater(len(rows), 100)
            self.assertTrue(all(math.isfinite(r["it_temperature_c"]) for r in rows))
            self.assertGreater(summary["pue"], 1.0)

    def test_hybrid_captures_most_heat(self):
        self.assertGreater(
            self.config["models"]["hybrid"]["local_capture_fraction"],
            self.config["models"]["direct_chip"]["local_capture_fraction"],
        )


if __name__ == "__main__":
    unittest.main()
