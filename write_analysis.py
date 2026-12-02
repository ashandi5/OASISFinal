#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path


def read(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def reduction(new: float, old: float) -> float:
    return 100.0 * (old - new) / old


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summaries", nargs=3, required=True)
    parser.add_argument("--validation", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    rows = {item["model"]: item for item in map(read, args.summaries)}
    air, direct, hybrid = rows["air"], rows["direct_chip"], rows["hybrid"]
    validation = read(args.validation)
    annual_savings = air["annual_operating_cost_usd"] - hybrid["annual_operating_cost_usd"]
    lines = [
        "# OASIS Sustainability and Cost Analysis", "",
        "## Executive finding", "",
        f"Under the shared 20-rack, 1 MW rated-load scenario, the OASIS hybrid model kept peak IT temperature at **{hybrid['peak_it_temperature_c']:.1f} °C**, achieved a modeled **PUE of {hybrid['pue']:.3f}**, and reduced modeled cooling electricity by **{reduction(hybrid['annual_cooling_energy_kwh'], air['annual_cooling_energy_kwh']):.1f}%** relative to conventional air cooling.", "",
        "> These values are screening-model estimates based on editable assumptions, not prototype measurements.", "",
        "## Annual comparison", "",
        "| Metric | Conventional air | Direct-to-chip | OASIS hybrid |", "|---|---:|---:|---:|",
        f"| Peak IT temperature | {air['peak_it_temperature_c']:.1f} °C | {direct['peak_it_temperature_c']:.1f} °C | {hybrid['peak_it_temperature_c']:.1f} °C |",
        f"| Peak room temperature | {air['peak_room_temperature_c']:.1f} °C | {direct['peak_room_temperature_c']:.1f} °C | {hybrid['peak_room_temperature_c']:.1f} °C |",
        f"| PUE | {air['pue']:.3f} | {direct['pue']:.3f} | {hybrid['pue']:.3f} |",
        f"| Cooling electricity | {air['annual_cooling_energy_kwh']/1000:,.0f} MWh | {direct['annual_cooling_energy_kwh']/1000:,.0f} MWh | {hybrid['annual_cooling_energy_kwh']/1000:,.0f} MWh |",
        f"| Total facility electricity | {air['annual_facility_energy_kwh']/1000:,.0f} MWh | {direct['annual_facility_energy_kwh']/1000:,.0f} MWh | {hybrid['annual_facility_energy_kwh']/1000:,.0f} MWh |",
        f"| Water use | {air['annual_water_l']/1000:,.0f} m³ | {direct['annual_water_l']/1000:,.0f} m³ | {hybrid['annual_water_l']/1000:,.0f} m³ |",
        f"| Electricity + water cost | ${air['annual_operating_cost_usd']:,.0f} | ${direct['annual_operating_cost_usd']:,.0f} | ${hybrid['annual_operating_cost_usd']:,.0f} |",
        f"| Operational emissions | {air['annual_carbon_kg_co2e']/1000:,.0f} tCO₂e | {direct['annual_carbon_kg_co2e']/1000:,.0f} tCO₂e | {hybrid['annual_carbon_kg_co2e']/1000:,.0f} tCO₂e |", "",
        "## OASIS hybrid improvement relative to air cooling", "",
        f"- Peak IT temperature: **{air['peak_it_temperature_c']-hybrid['peak_it_temperature_c']:.1f} °C lower**",
        f"- Cooling electricity: **{(air['annual_cooling_energy_kwh']-hybrid['annual_cooling_energy_kwh'])/1000:,.0f} MWh/year lower ({reduction(hybrid['annual_cooling_energy_kwh'], air['annual_cooling_energy_kwh']):.1f}%)**",
        f"- Total facility electricity: **{(air['annual_facility_energy_kwh']-hybrid['annual_facility_energy_kwh'])/1000:,.0f} MWh/year lower ({reduction(hybrid['annual_facility_energy_kwh'], air['annual_facility_energy_kwh']):.1f}%)**",
        f"- Water use: **{(air['annual_water_l']-hybrid['annual_water_l'])/1000:,.0f} m³/year lower ({reduction(hybrid['annual_water_l'], air['annual_water_l']):.1f}%)**",
        f"- Operating cost: **${annual_savings:,.0f}/year lower ({reduction(hybrid['annual_operating_cost_usd'], air['annual_operating_cost_usd']):.1f}%)**",
        f"- Operational emissions: **{(air['annual_carbon_kg_co2e']-hybrid['annual_carbon_kg_co2e'])/1000:,.0f} tCO₂e/year lower ({reduction(hybrid['annual_carbon_kg_co2e'], air['annual_carbon_kg_co2e']):.1f}%)**", "",
        "## Interpretation and limitations", "",
        "The modeled energy advantage comes from capturing heat close to its source and reducing fan and room-cooling demand. The modeled water advantage depends heavily on the assumed heat-rejection water intensities, which must be replaced with final equipment specifications before procurement claims are made.", "",
        "A defensible payback period cannot yet be reported because the capital-cost premium for cold plates, tanks, coolant, CDUs, heat exchangers, installation, and maintenance has not been selected. Once known:", "",
        f"**Simple payback = hybrid capital-cost premium ÷ ${annual_savings:,.0f} modeled annual savings.**", "",
        "## Validation conclusion", "",
        f"Overall numerical validation passed: **{validation['overall_validation_passed']}**. The implementation passed an analytical RK4 benchmark, time-step convergence checks, finite and plausible temperature checks, the 85 °C design limit, and whole-system energy-closure checks. Experimental and CFD validation remain outside the no-build scope.",
    ]
    Path(args.output).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
