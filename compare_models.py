#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt


def load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def pct_reduction(value: float, baseline: float) -> float:
    return 100.0 * (baseline - value) / baseline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summaries", nargs=3, required=True)
    parser.add_argument("--csvs", nargs=3, required=True)
    parser.add_argument("--table", required=True)
    parser.add_argument("--markdown", required=True)
    parser.add_argument("--figure", required=True)
    parser.add_argument("--temperature-figure", required=True)
    args = parser.parse_args()
    summaries = [load_json(path) for path in args.summaries]
    baseline = next(row for row in summaries if row["model"] == "air")
    fields = [
        "model", "display_name", "local_capture_fraction", "peak_it_temperature_c",
        "peak_room_temperature_c", "pue", "annual_cooling_energy_kwh",
        "annual_water_l", "annual_operating_cost_usd", "annual_carbon_kg_co2e",
        "cooling_energy_reduction_vs_air_pct", "water_reduction_vs_air_pct",
        "operating_cost_reduction_vs_air_pct", "safe_temperature",
    ]
    comparison = []
    for row in summaries:
        output = {key: row[key] for key in fields if key in row}
        output.update({
            "cooling_energy_reduction_vs_air_pct": pct_reduction(row["annual_cooling_energy_kwh"], baseline["annual_cooling_energy_kwh"]),
            "water_reduction_vs_air_pct": pct_reduction(row["annual_water_l"], baseline["annual_water_l"]),
            "operating_cost_reduction_vs_air_pct": pct_reduction(row["annual_operating_cost_usd"], baseline["annual_operating_cost_usd"]),
        })
        comparison.append(output)
    Path(args.table).parent.mkdir(parents=True, exist_ok=True)
    with open(args.table, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(comparison)

    lines = [
        "# OASIS Three-Model Comparison", "",
        "> These are comparative screening-model outputs based on editable assumptions, not prototype measurements.", "",
        "| Cooling model | Heat captured locally | Peak IT temp (°C) | PUE | Annual cooling (MWh) | Annual water (m³) | Annual operating cost | Cooling reduction vs air | Water reduction vs air |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in comparison:
        lines.append(
            f"| {row['display_name']} | {100*row['local_capture_fraction']:.0f}% | "
            f"{row['peak_it_temperature_c']:.1f} | {row['pue']:.3f} | "
            f"{row['annual_cooling_energy_kwh']/1000:,.0f} | {row['annual_water_l']/1000:,.0f} | "
            f"${row['annual_operating_cost_usd']:,.0f} | {row['cooling_energy_reduction_vs_air_pct']:.1f}% | "
            f"{row['water_reduction_vs_air_pct']:.1f}% |"
        )
    lines.extend(["", "The baseline is conventional air cooling. Annual values extrapolate the simulated 24-hour Phoenix profile across 365 days."])
    Path(args.markdown).write_text("\n".join(lines) + "\n", encoding="utf-8")

    labels = ["Air", "Direct-to-chip", "Hybrid"]
    cooling = [r["annual_cooling_energy_kwh"] / 1000 for r in comparison]
    water = [r["annual_water_l"] / 1000 for r in comparison]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].bar(labels, cooling, color=["#778da9", "#2a9d8f", "#0b6e4f"])
    axes[0].set_ylabel("Annual cooling energy (MWh)")
    axes[0].set_title("Cooling Energy")
    axes[1].bar(labels, water, color=["#778da9", "#2a9d8f", "#0b6e4f"])
    axes[1].set_ylabel("Annual water use (m³)")
    axes[1].set_title("Water Consumption")
    fig.suptitle("OASIS Cooling Architecture Comparison")
    fig.tight_layout()
    Path(args.figure).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.figure, dpi=220, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    for path, label, color in zip(args.csvs, labels, ["#778da9", "#2a9d8f", "#0b6e4f"]):
        hours, temperatures = [], []
        with open(path, encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                hours.append(float(row["time_s"]) / 3600.0)
                temperatures.append(float(row["it_temperature_c"]))
        ax.plot(hours, temperatures, label=label, color=color, linewidth=2)
    ax.axhline(85, color="#c1121f", linestyle="--", label="85 °C limit")
    ax.set(xlabel="Time (hours)", ylabel="IT hardware temperature (°C)", title="24-Hour Thermal Response")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(args.temperature_figure, dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
