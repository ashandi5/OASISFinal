"""Transient RK4 models for the three OASIS cooling architectures.

The models are engineering screening models, not CFD.  Four lumped thermal
nodes are integrated: IT hardware, local cooling medium, facility heat-rejection
loop, and room air.  All calculations use SI units.
"""

from __future__ import annotations

import csv
import json
import math
from copy import deepcopy
from pathlib import Path
from typing import Callable, Iterable, Sequence


State = list[float]


def load_config(path: str | Path) -> dict:
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def step_profile(points: Iterable[Sequence[float]]) -> Callable[[float], float]:
    data = sorted((float(t), float(v)) for t, v in points)
    if not data:
        raise ValueError("A profile cannot be empty")

    def evaluate(t: float) -> float:
        value = data[0][1]
        for start, candidate in data:
            if t < start:
                break
            value = candidate
        return value

    return evaluate


def rk4_step(function, time_s: float, state: Sequence[float], dt_s: float) -> State:
    k1 = function(time_s, state)
    y2 = [y + 0.5 * dt_s * k for y, k in zip(state, k1)]
    k2 = function(time_s + 0.5 * dt_s, y2)
    y3 = [y + 0.5 * dt_s * k for y, k in zip(state, k2)]
    k3 = function(time_s + 0.5 * dt_s, y3)
    y4 = [y + dt_s * k for y, k in zip(state, k3)]
    k4 = function(time_s + dt_s, y4)
    return [
        y + dt_s * (a + 2.0 * b + 2.0 * c + d) / 6.0
        for y, a, b, c, d in zip(state, k1, k2, k3, k4)
    ]


def validate_config(config: dict, model_name: str) -> None:
    if model_name not in config["models"]:
        raise KeyError(f"Unknown model: {model_name}")
    model = config["models"][model_name]
    site = config["site"]
    simulation = config["simulation"]
    if site["rack_count"] <= 0 or site["rated_heat_per_rack_w"] <= 0:
        raise ValueError("Rack count and rack heat must be positive")
    if simulation["duration_s"] <= 0 or simulation["time_step_s"] <= 0:
        raise ValueError("Duration and time step must be positive")
    if not 0.0 <= model["local_capture_fraction"] <= 1.0:
        raise ValueError("local_capture_fraction must be between 0 and 1")
    if not 0.0 < model["ups_efficiency"] <= 1.0:
        raise ValueError("ups_efficiency must be in (0, 1]")
    positive_keys = [
        "it_capacitance_j_per_k", "local_capacitance_j_per_k",
        "sink_capacitance_j_per_k", "room_capacitance_j_per_k",
        "chip_effective_conductance_w_per_k",
        "local_to_sink_conductance_w_per_k",
        "sink_to_ambient_conductance_w_per_k",
        "room_cooling_conductance_w_per_k", "maximum_heat_rejection_w",
        "facility_cooling_cop", "room_cooling_cop",
    ]
    for key in positive_keys:
        if model[key] <= 0:
            raise ValueError(f"{model_name}.{key} must be positive")


def _model_functions(config: dict, model_name: str):
    validate_config(config, model_name)
    model = config["models"][model_name]
    site = config["site"]
    profiles = config["profiles"]
    load_fraction = step_profile(profiles["rack_load_fraction"])
    ambient = step_profile(profiles["ambient_temperature_c"])
    room_supply = step_profile(profiles["room_supply_temperature_c"])
    capacity = step_profile(profiles["heat_rejection_capacity_fraction"])
    capture = float(model["local_capture_fraction"])

    def diagnostics(time_s: float, state: Sequence[float]) -> dict:
        t_it, t_local, t_sink, t_room = state
        it_heat_w = (
            site["rack_count"] * site["rated_heat_per_rack_w"]
            * max(0.0, load_fraction(time_s))
        )
        effective_cooling_temp = capture * t_local + (1.0 - capture) * t_room
        chip_heat_out_w = model["chip_effective_conductance_w_per_k"] * (
            t_it - effective_cooling_temp
        )
        local_heat_w = capture * chip_heat_out_w
        room_heat_w = (1.0 - capture) * chip_heat_out_w
        local_to_sink_w = model["local_to_sink_conductance_w_per_k"] * (
            t_local - t_sink
        )
        # An active chiller or liquid-cooling CDU maintains the facility-loop
        # reference temperature. Its electrical cost is represented by COP.
        reject_potential_w = model["sink_to_ambient_conductance_w_per_k"] * max(
            t_sink - model["heat_rejection_reference_temperature_c"], 0.0
        )
        heat_rejection_w = min(
            reject_potential_w,
            model["maximum_heat_rejection_w"] * max(0.0, capacity(time_s)),
        )
        room_cooling_w = max(
            model["room_cooling_conductance_w_per_k"]
            * (t_room - room_supply(time_s)),
            0.0,
        )
        facility_cooling_power_w = heat_rejection_w / model["facility_cooling_cop"]
        room_cooling_power_w = room_cooling_w / model["room_cooling_cop"]
        auxiliary_power_w = model["auxiliary_power_fraction_of_it"] * it_heat_w
        cooling_power_w = facility_cooling_power_w + room_cooling_power_w + auxiliary_power_w
        input_power_w = it_heat_w / model["ups_efficiency"] + cooling_power_w + site["fixed_other_power_w"]
        return {
            "load_fraction": load_fraction(time_s),
            "ambient_temperature_c": ambient(time_s),
            "it_heat_w": it_heat_w,
            "chip_heat_out_w": chip_heat_out_w,
            "local_heat_w": local_heat_w,
            "room_heat_w": room_heat_w,
            "local_to_sink_w": local_to_sink_w,
            "heat_rejection_w": heat_rejection_w,
            "room_cooling_w": room_cooling_w,
            "cooling_power_w": cooling_power_w,
            "facility_input_power_w": input_power_w,
        }

    def derivative(time_s: float, state: Sequence[float]) -> State:
        d = diagnostics(time_s, state)
        return [
            (d["it_heat_w"] - d["chip_heat_out_w"]) / model["it_capacitance_j_per_k"],
            (d["local_heat_w"] - d["local_to_sink_w"]) / model["local_capacitance_j_per_k"],
            (d["local_to_sink_w"] - d["heat_rejection_w"]) / model["sink_capacitance_j_per_k"],
            (d["room_heat_w"] - d["room_cooling_w"]) / model["room_capacitance_j_per_k"],
        ]

    return derivative, diagnostics


def _trapezoid(rows: list[dict], key: str) -> float:
    total = 0.0
    for left, right in zip(rows, rows[1:]):
        dt = right["time_s"] - left["time_s"]
        total += 0.5 * dt * (left[key] + right[key])
    return total


def simulate_model(config: dict, model_name: str, time_step_s: float | None = None) -> tuple[list[dict], dict]:
    cfg = deepcopy(config)
    if time_step_s is not None:
        cfg["simulation"]["time_step_s"] = float(time_step_s)
    validate_config(cfg, model_name)
    sim = cfg["simulation"]
    model = cfg["models"][model_name]
    derivative, diagnostics = _model_functions(cfg, model_name)
    state = [
        sim["initial_it_temperature_c"], sim["initial_local_temperature_c"],
        sim["initial_sink_temperature_c"], sim["initial_room_temperature_c"],
    ]
    time_s = 0.0
    duration_s = float(sim["duration_s"])
    dt_s = float(sim["time_step_s"])
    rows: list[dict] = []
    while time_s <= duration_s + 1e-9:
        d = diagnostics(time_s, state)
        rows.append({
            "time_s": time_s,
            "it_temperature_c": state[0],
            "local_temperature_c": state[1],
            "sink_temperature_c": state[2],
            "room_temperature_c": state[3],
            **d,
        })
        if time_s >= duration_s:
            break
        actual_dt = min(dt_s, duration_s - time_s)
        state = rk4_step(derivative, time_s, state, actual_dt)
        if not all(math.isfinite(value) for value in state):
            raise FloatingPointError(f"Non-finite state in {model_name} at {time_s}s")
        time_s += actual_dt

    seconds = duration_s
    it_energy_kwh = _trapezoid(rows, "it_heat_w") / 3.6e6
    cooling_energy_kwh = _trapezoid(rows, "cooling_power_w") / 3.6e6
    facility_energy_kwh = _trapezoid(rows, "facility_input_power_w") / 3.6e6
    rejected_heat_kwh = (
        _trapezoid(rows, "heat_rejection_w") + _trapezoid(rows, "room_cooling_w")
    ) / 3.6e6
    annual_factor = 365.0 * 86400.0 / seconds
    annual_it_kwh = it_energy_kwh * annual_factor
    annual_cooling_kwh = cooling_energy_kwh * annual_factor
    annual_facility_kwh = facility_energy_kwh * annual_factor
    annual_water_l = rejected_heat_kwh * annual_factor * model["water_l_per_kwh_heat_rejected"]
    annual_cost = annual_facility_kwh * cfg["economics"]["electricity_usd_per_kwh"] + (
        annual_water_l / 1000.0 * cfg["economics"]["water_usd_per_m3"]
    )
    annual_carbon_kg = annual_facility_kwh * cfg["economics"]["grid_kg_co2e_per_kwh"]
    summary = {
        "model": model_name,
        "display_name": model["display_name"],
        "local_capture_fraction": model["local_capture_fraction"],
        "peak_it_temperature_c": max(r["it_temperature_c"] for r in rows),
        "peak_room_temperature_c": max(r["room_temperature_c"] for r in rows),
        "average_it_load_kw": it_energy_kwh / (seconds / 3600.0),
        "annual_it_energy_kwh": annual_it_kwh,
        "annual_cooling_energy_kwh": annual_cooling_kwh,
        "annual_facility_energy_kwh": annual_facility_kwh,
        "annual_water_l": annual_water_l,
        "annual_operating_cost_usd": annual_cost,
        "annual_carbon_kg_co2e": annual_carbon_kg,
        "pue": annual_facility_kwh / annual_it_kwh,
        "safe_temperature": max(r["it_temperature_c"] for r in rows) <= sim["maximum_it_temperature_c"],
        "assumption_note": "Screening-model output using editable assumptions; not measured prototype data.",
    }
    return rows, summary


def write_csv(rows: list[dict], path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_json(data: dict, path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
