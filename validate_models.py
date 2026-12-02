#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from oasis.models import load_config, rk4_step, simulate_model


def rk4_analytical_error() -> float:
    state = [1.0]
    t = 0.0
    dt = 0.1
    for _ in range(100):
        state = rk4_step(lambda _t, y: [-0.2 * y[0]], t, state, dt)
        t += dt
    return abs(state[0] - math.exp(-0.2 * t))


def integration_closure(rows: list[dict], config: dict, model_name: str) -> float:
    model = config["models"][model_name]
    caps = [
        model["it_capacitance_j_per_k"], model["local_capacitance_j_per_k"],
        model["sink_capacitance_j_per_k"], model["room_capacitance_j_per_k"],
    ]
    temperature_keys = ["it_temperature_c", "local_temperature_c", "sink_temperature_c", "room_temperature_c"]
    stored_change = sum(c * (rows[-1][key] - rows[0][key]) for c, key in zip(caps, temperature_keys))
    net_input = 0.0
    gross_input = 0.0
    for left, right in zip(rows, rows[1:]):
        dt = right["time_s"] - left["time_s"]
        for row, weight in ((left, 0.5), (right, 0.5)):
            net = row["it_heat_w"] - row["heat_rejection_w"] - row["room_cooling_w"]
            net_input += weight * dt * net
            gross_input += weight * dt * row["it_heat_w"]
    return abs(stored_change - net_input) / max(gross_input, 1.0)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    config = load_config(args.config)
    report = {"rk4_analytical_error": rk4_analytical_error(), "models": {}}
    all_passed = report["rk4_analytical_error"] < 1e-7
    for name in ["air", "direct_chip", "hybrid"]:
        rows, summary = simulate_model(config, name)
        _, fine_summary = simulate_model(config, name, config["simulation"]["time_step_s"] / 2.0)
        convergence_error_c = abs(summary["peak_it_temperature_c"] - fine_summary["peak_it_temperature_c"])
        closure = integration_closure(rows, config, name)
        finite = all(math.isfinite(value) for row in rows for key, value in row.items() if key.endswith("_c"))
        plausible = all(-20.0 <= row["it_temperature_c"] <= 150.0 for row in rows)
        passed = convergence_error_c < 0.10 and closure < 0.002 and finite and plausible
        all_passed = all_passed and passed
        report["models"][name] = {
            "rk4_step_halving_peak_error_c": convergence_error_c,
            "energy_closure_relative_error": closure,
            "all_temperatures_finite": finite,
            "temperatures_within_screening_bounds": plausible,
            "below_85c_design_limit": summary["safe_temperature"],
            "validation_passed": passed,
        }
    report["overall_validation_passed"] = all_passed
    report["scope_note"] = "Numerical and internal-physics validation only. Experimental and CFD validation remain outside the current no-build project scope."
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if not all_passed:
        raise SystemExit("Validation failed; inspect validation report")
    print("All numerical validation checks passed")


if __name__ == "__main__":
    main()
