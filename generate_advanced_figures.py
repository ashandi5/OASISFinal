#!/usr/bin/env python3
"""Generate detailed, poster-ready figures for the OASIS cooling study.

Run from the OASIS_complete directory:
    PYTHONPATH=. python scripts/generate_advanced_figures.py

All figures are based on the same configuration and RK4 model used by the
main OASIS workflow. Outputs are written to advanced_poster/.
"""

from __future__ import annotations

import copy
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

from oasis.models import load_config, simulate_model


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "advanced_poster"
FIG = OUT / "figures"
DATA = OUT / "data"

ORDER = ["air", "direct_chip", "hybrid"]
SHORT = {"air": "Air", "direct_chip": "Direct-to-chip", "hybrid": "OASIS hybrid"}
COLOR = {"air": "#6B7280", "direct_chip": "#2878D0", "hybrid": "#00A878"}
NAVY = "#17324D"
ORANGE = "#F28E2B"
PURPLE = "#7F56D9"
RED = "#D92D20"


def style() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.edgecolor": "#98A2B3",
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": "#475467",
        "ytick.color": "#475467",
        "text.color": "#344054",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "legend.frameon": False,
    })


def save(name: str) -> None:
    plt.savefig(FIG / name, dpi=320, bbox_inches="tight", facecolor="white")
    plt.close()


def baseline_data():
    cfg = load_config(ROOT / "config" / "oasis_config.json")
    rows, summaries = {}, {}
    for model in ORDER:
        rows[model], summaries[model] = simulate_model(cfg, model)
    return cfg, rows, summaries


def hours(rows):
    return np.array([r["time_s"] for r in rows]) / 3600.0


def series(rows, key):
    return np.array([r[key] for r in rows], dtype=float)


def annual_component_energy(cfg, summaries):
    other_mwh = cfg["site"]["fixed_other_power_w"] * 8760 / 1e6
    output = {}
    for model in ORDER:
        s = summaries[model]
        it_mwh = s["annual_it_energy_kwh"] / 1000
        ups_loss_mwh = it_mwh * (1 / cfg["models"][model]["ups_efficiency"] - 1)
        cooling_mwh = s["annual_cooling_energy_kwh"] / 1000
        output[model] = {
            "IT compute": it_mwh,
            "UPS loss": ups_loss_mwh,
            "Cooling": cooling_mwh,
            "Other facility": other_mwh,
        }
    return output


def figure_01_system_dynamics(cfg, rows, summaries):
    fig, axes = plt.subplots(2, 2, figsize=(13, 8), sharex=True)
    ax = axes[0, 0]
    for m in ORDER:
        ax.plot(hours(rows[m]), series(rows[m], "it_temperature_c"), lw=2.2, color=COLOR[m], label=SHORT[m])
        peak_idx = int(np.argmax(series(rows[m], "it_temperature_c")))
        ax.scatter(hours(rows[m])[peak_idx], series(rows[m], "it_temperature_c")[peak_idx], s=28, color=COLOR[m], zorder=3)
    ax.axhline(cfg["simulation"]["maximum_it_temperature_c"], color=RED, ls="--", lw=1.3, label="85°C limit")
    ax.set_title("IT hardware temperature")
    ax.set_ylabel("Temperature (°C)")
    ax.legend(ncol=2, fontsize=8.5)
    ax.grid(alpha=.2)

    ax = axes[0, 1]
    for m in ORDER:
        ax.plot(hours(rows[m]), series(rows[m], "room_temperature_c"), lw=2.2, color=COLOR[m], label=SHORT[m])
    ax.axhline(23, color="#98A2B3", ls=":", lw=1.2, label="23°C supply")
    ax.set_title("Room-air temperature")
    ax.set_ylabel("Temperature (°C)")
    ax.grid(alpha=.2)

    ax = axes[1, 0]
    hr = hours(rows["hybrid"])
    ax.plot(hr, series(rows["hybrid"], "it_temperature_c"), color=COLOR["hybrid"], lw=2.2, label="IT hardware")
    ax.plot(hr, series(rows["hybrid"], "local_temperature_c"), color="#12B5CB", lw=2, label="Local coolant")
    ax.plot(hr, series(rows["hybrid"], "sink_temperature_c"), color=PURPLE, lw=2, label="Facility loop")
    ax.plot(hr, series(rows["hybrid"], "room_temperature_c"), color="#98A2B3", lw=1.8, label="Room air")
    ax.set_title("OASIS four-node thermal state")
    ax.set_ylabel("Temperature (°C)")
    ax.set_xlabel("Hour of design day")
    ax.legend(ncol=2, fontsize=8.5)
    ax.grid(alpha=.2)

    ax = axes[1, 1]
    load = series(rows["air"], "load_fraction") * 100
    ambient = series(rows["air"], "ambient_temperature_c")
    ax.step(hr, load, where="post", color=ORANGE, lw=2.2, label="IT load")
    ax.fill_between(hr, load, step="post", color=ORANGE, alpha=.12)
    ax.set_ylabel("IT load (%)", color=ORANGE)
    ax.set_xlabel("Hour of design day")
    ax.set_title("Applied load and Phoenix ambient profile")
    ax.grid(alpha=.2)
    ax2 = ax.twinx()
    ax2.step(hr, ambient, where="post", color=PURPLE, lw=2.2, label="Ambient")
    ax2.set_ylabel("Ambient temperature (°C)", color=PURPLE)
    handles = [Line2D([0], [0], color=ORANGE, lw=2.2, label="IT load"), Line2D([0], [0], color=PURPLE, lw=2.2, label="Ambient")]
    ax.legend(handles=handles, loc="upper left", fontsize=8.5)

    for ax in axes.flat:
        ax.set_xlim(0, 24)
    fig.suptitle("OASIS transient thermal simulation: complete 24-hour system behavior", fontsize=18, weight="bold", color=NAVY)
    fig.text(.5, .01, "Shared 20-rack scenario; RK4 time step = 30 s. Markers identify peak IT temperatures.", ha="center", color="#667085")
    fig.tight_layout(rect=(0, .035, 1, .95))
    save("01_system_dynamics.png")


def figure_02_energy_composition(cfg, summaries):
    components = annual_component_energy(cfg, summaries)
    labels = [SHORT[m] for m in ORDER]
    x = np.arange(3)
    keys = ["IT compute", "UPS loss", "Cooling", "Other facility"]
    colors = ["#17324D", "#F6C85F", "#4C9BE8", "#B8C0CC"]
    bottom = np.zeros(3)
    fig, ax = plt.subplots(figsize=(10.5, 6.3))
    for key, c in zip(keys, colors):
        vals = np.array([components[m][key] for m in ORDER])
        bars = ax.bar(x, vals, bottom=bottom, width=.62, color=c, label=key)
        if key in ("Cooling", "Other facility"):
            ax.bar_label(bars, labels=[f"{v:,.0f}" for v in vals], label_type="center", fontsize=8.5,
                         color="white" if key == "Cooling" else "#344054", weight="bold")
        bottom += vals
    for i, total in enumerate(bottom):
        ax.text(i, total + 120, f"{total:,.0f} MWh", ha="center", weight="bold", color=NAVY)
    ax.set_xticks(x, labels)
    ax.set_ylabel("Annual facility electricity (MWh/year)")
    ax.set_title("Where facility electricity goes", color=NAVY, fontsize=17)
    ax.grid(axis="y", alpha=.2)
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(.5, 1.01))
    ax.set_ylim(0, max(bottom) * 1.14)
    ax.text(.02, .97, "Cooling electricity is the main design-dependent difference.", transform=ax.transAxes,
            va="top", color="#667085")
    fig.tight_layout()
    save("02_energy_composition.png")
    return components


def figure_03_improvement_lollipop(summaries):
    air, hyb = summaries["air"], summaries["hybrid"]
    metrics = [
        ("Water use", 100 * (1 - hyb["annual_water_l"] / air["annual_water_l"])),
        ("Cooling electricity", 100 * (1 - hyb["annual_cooling_energy_kwh"] / air["annual_cooling_energy_kwh"])),
        ("Operating cost", 100 * (1 - hyb["annual_operating_cost_usd"] / air["annual_operating_cost_usd"])),
        ("Facility electricity", 100 * (1 - hyb["annual_facility_energy_kwh"] / air["annual_facility_energy_kwh"])),
        ("Operational emissions", 100 * (1 - hyb["annual_carbon_kg_co2e"] / air["annual_carbon_kg_co2e"])),
        ("Peak IT temperature", 100 * (1 - hyb["peak_it_temperature_c"] / air["peak_it_temperature_c"])),
    ]
    metrics.sort(key=lambda x: x[1])
    names = [m[0] for m in metrics]
    vals = np.array([m[1] for m in metrics])
    y = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    ax.hlines(y, 0, vals, color="#B7E4D5", lw=5)
    ax.scatter(vals, y, s=145, color=COLOR["hybrid"], edgecolor="white", linewidth=1.5, zorder=3)
    for yi, v in zip(y, vals):
        ax.text(v + 1.7, yi, f"{v:.1f}%", va="center", weight="bold", color=NAVY)
    ax.set_yticks(y, names)
    ax.set_xlim(0, 105)
    ax.set_xlabel("Reduction relative to conventional air cooling (%)")
    ax.set_title("OASIS improvement across six performance measures", color=NAVY, fontsize=17)
    ax.grid(axis="x", alpha=.2)
    ax.axvline(0, color="#98A2B3", lw=1)
    fig.tight_layout()
    save("03_improvement_lollipop.png")


def figure_04_tradeoff_map(summaries):
    fig, ax = plt.subplots(figsize=(9.5, 6.5))
    water = np.array([summaries[m]["annual_water_l"] / 1000 for m in ORDER])
    sizes = 350 + 1800 * np.sqrt(water / water.max())
    for i, m in enumerate(ORDER):
        s = summaries[m]
        x = s["annual_operating_cost_usd"] / 1000
        y = s["annual_carbon_kg_co2e"] / 1000
        ax.scatter(x, y, s=sizes[i], color=COLOR[m], alpha=.78, edgecolor="white", linewidth=2)
        dx = 10 if m != "air" else -58
        dy = 35 if m == "hybrid" else 40
        ax.annotate(f"{SHORT[m]}\nWater: {water[i]:,.0f} m³/yr\nPeak: {s['peak_it_temperature_c']:.1f}°C",
                    (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=9, weight="bold",
                    arrowprops=dict(arrowstyle="-", color=COLOR[m], lw=1.2))
    ax.set_xlabel("Annual operating cost ($ thousands/year)")
    ax.set_ylabel("Operational emissions (tCO₂e/year)")
    ax.set_title("Multi-objective sustainability tradeoff map", color=NAVY, fontsize=17)
    ax.grid(alpha=.2)
    ax.text(.02, .02, "Lower-left is better. Bubble area represents annual water use.", transform=ax.transAxes,
            color="#667085")
    ax.margins(x=.16, y=.18)
    fig.tight_layout()
    save("04_sustainability_tradeoff_map.png")


def figure_05_hourly_power(rows):
    fig, axes = plt.subplots(2, 1, figsize=(11.5, 7), sharex=True)
    for m in ORDER:
        hr = hours(rows[m])
        axes[0].plot(hr, series(rows[m], "cooling_power_w") / 1000, lw=2.1, color=COLOR[m], label=SHORT[m])
        axes[1].plot(hr, series(rows[m], "facility_input_power_w") / 1000, lw=2.1, color=COLOR[m], label=SHORT[m])
    axes[0].set_title("Cooling-system electrical demand")
    axes[0].set_ylabel("Cooling power (kW)")
    axes[1].set_title("Total facility electrical demand")
    axes[1].set_ylabel("Facility power (kW)")
    axes[1].set_xlabel("Hour of design day")
    for ax in axes:
        ax.grid(alpha=.2)
        ax.legend(ncol=3, fontsize=8.5)
        ax.set_xlim(0, 24)
    fig.suptitle("Hourly power demand under the same computing load", fontsize=18, weight="bold", color=NAVY)
    fig.tight_layout(rect=(0, 0, 1, .95))
    save("05_hourly_power_demand.png")


def load_scalability(cfg):
    multipliers = np.array([.60, .70, .80, .90, 1.00, 1.10])
    records = []
    for mult in multipliers:
        for m in ORDER:
            c = copy.deepcopy(cfg)
            c["profiles"]["rack_load_fraction"] = [[t, min(1.0, f * float(mult))]
                                                        for t, f in cfg["profiles"]["rack_load_fraction"]]
            _, s = simulate_model(c, m)
            records.append({"load_multiplier": mult, "model": m, "average_it_load_kw": s["average_it_load_kw"],
                            "peak_it_temperature_c": s["peak_it_temperature_c"], "pue": s["pue"],
                            "annual_cooling_energy_kwh": s["annual_cooling_energy_kwh"]})
    with (DATA / "load_scalability.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=records[0].keys()); w.writeheader(); w.writerows(records)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))
    for m in ORDER:
        subset = [r for r in records if r["model"] == m]
        x = [r["average_it_load_kw"] for r in subset]
        axes[0].plot(x, [r["peak_it_temperature_c"] for r in subset], marker="o", lw=2.1, color=COLOR[m], label=SHORT[m])
        axes[1].plot(x, [r["pue"] for r in subset], marker="o", lw=2.1, color=COLOR[m], label=SHORT[m])
    axes[0].axhline(cfg["simulation"]["maximum_it_temperature_c"], color=RED, ls="--", lw=1.2)
    axes[0].set_title("Thermal scalability")
    axes[0].set_ylabel("Peak IT temperature (°C)")
    axes[1].set_title("Efficiency across load levels")
    axes[1].set_ylabel("PUE")
    for ax in axes:
        ax.set_xlabel("Average IT load (kW)")
        ax.grid(alpha=.2)
        ax.legend(fontsize=8.5)
    fig.suptitle("Performance as computing load changes", fontsize=17, weight="bold", color=NAVY)
    fig.tight_layout(rect=(0, 0, 1, .93))
    save("06_load_scalability.png")


def sensitivity(cfg, summaries):
    capture = np.array([.80, .85, .90, .94, .98, .99])
    cop = np.array([4.0, 5.0, 6.0, 7.5, 9.0])
    cooling_reduction = np.zeros((len(cop), len(capture)))
    peak = np.zeros_like(cooling_reduction)
    pue = np.zeros_like(cooling_reduction)
    air = summaries["air"]
    records = []
    for i, cval in enumerate(cop):
        for j, hval in enumerate(capture):
            c = copy.deepcopy(cfg)
            c["models"]["hybrid"]["facility_cooling_cop"] = float(cval)
            c["models"]["hybrid"]["local_capture_fraction"] = float(hval)
            _, s = simulate_model(c, "hybrid")
            cooling_reduction[i, j] = 100 * (1 - s["annual_cooling_energy_kwh"] / air["annual_cooling_energy_kwh"])
            peak[i, j] = s["peak_it_temperature_c"]
            pue[i, j] = s["pue"]
            records.append({"local_capture_fraction": hval, "facility_cop": cval,
                            "cooling_reduction_vs_air_pct": cooling_reduction[i, j],
                            "peak_it_temperature_c": peak[i, j], "pue": pue[i, j]})
    with (DATA / "capture_cop_sensitivity.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=records[0].keys()); w.writeheader(); w.writerows(records)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
    panels = [(cooling_reduction, "Cooling reduction vs air (%)", "YlGn", ".1f"),
              (peak, "Peak IT temperature (°C)", "YlOrRd", ".1f"),
              (pue, "PUE", "Blues_r", ".3f")]
    for ax, (z, title, cmap, fmt) in zip(axes, panels):
        im = ax.imshow(z, aspect="auto", cmap=cmap)
        ax.set_xticks(range(len(capture)), [f"{100*v:.0f}%" for v in capture])
        ax.set_yticks(range(len(cop)), [f"{v:g}" for v in cop])
        ax.set_xlabel("Local heat capture")
        ax.set_ylabel("Facility cooling COP")
        ax.set_title(title)
        threshold = (z.min() + z.max()) / 2
        for i in range(z.shape[0]):
            for j in range(z.shape[1]):
                ax.text(j, i, format(z[i, j], fmt), ha="center", va="center", fontsize=8,
                        color="white" if (z[i, j] > threshold and cmap != "Blues_r") else "black")
        fig.colorbar(im, ax=ax, shrink=.74)
    fig.suptitle("Sensitivity of OASIS results to two major assumptions", fontsize=18, weight="bold", color=NAVY)
    fig.tight_layout(rect=(0, 0, 1, .92))
    save("07_capture_cop_sensitivity.png")


def validation_convergence(cfg):
    # The liquid-loop models are relatively stiff, so convergence is evaluated
    # over the stable RK4 step range used by the production workflow.
    steps = np.array([30., 20., 15., 10., 5.])
    reference_dt = 2.5
    reference_rows = {}
    records = []
    for m in ORDER:
        reference_rows[m], _ = simulate_model(cfg, m, time_step_s=reference_dt)
        ref_peak = max(r["it_temperature_c"] for r in reference_rows[m])
        for dt in steps:
            _, s = simulate_model(cfg, m, time_step_s=float(dt))
            records.append({"model": m, "time_step_s": dt,
                            "peak_temperature_error_c": abs(s["peak_it_temperature_c"] - ref_peak)})
    with (DATA / "rk4_convergence.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=records[0].keys()); w.writeheader(); w.writerows(records)
    validation = json.loads((ROOT / "validation" / "validation_report.json").read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))
    for m in ORDER:
        subset = [r for r in records if r["model"] == m]
        axes[0].loglog([r["time_step_s"] for r in subset],
                       [max(r["peak_temperature_error_c"], 1e-14) for r in subset],
                       marker="o", lw=2, color=COLOR[m], label=SHORT[m])
    axes[0].invert_xaxis()
    axes[0].set_xlabel("RK4 time step (s), smaller →")
    axes[0].set_ylabel("Peak-temperature error vs 2.5 s reference (°C)")
    axes[0].set_title("Time-step convergence")
    axes[0].grid(which="both", alpha=.2)
    axes[0].legend(fontsize=8.5)
    closure = [100 * validation["models"][m]["energy_closure_relative_error"] for m in ORDER]
    bars = axes[1].bar([SHORT[m] for m in ORDER], closure, color=[COLOR[m] for m in ORDER], width=.64)
    axes[1].bar_label(bars, labels=[f"{v:.4f}%" for v in closure], padding=4, weight="bold")
    axes[1].set_ylabel("Relative energy-closure error (%)")
    axes[1].set_title("Whole-system energy closure")
    axes[1].grid(axis="y", alpha=.2)
    axes[1].set_ylim(0, max(closure) * 1.28)
    fig.suptitle("Numerical verification of the simulation", fontsize=17, weight="bold", color=NAVY)
    fig.tight_layout(rect=(0, 0, 1, .92))
    save("08_numerical_validation.png")


def figure_09_cost_waterfall(cfg, summaries):
    air, hyb = summaries["air"], summaries["hybrid"]
    rate = cfg["economics"]["electricity_usd_per_kwh"]
    water_rate = cfg["economics"]["water_usd_per_m3"]
    electricity_saving = (air["annual_facility_energy_kwh"] - hyb["annual_facility_energy_kwh"]) * rate
    water_saving = (air["annual_water_l"] - hyb["annual_water_l"]) / 1000 * water_rate
    start = air["annual_operating_cost_usd"]
    end = hyb["annual_operating_cost_usd"]
    labels = ["Air baseline", "Electricity\nsavings", "Water\nsavings", "OASIS total"]
    values = [start, -electricity_saving, -water_saving, end]
    bottoms = [0, start - electricity_saving, end, 0]
    colors = [COLOR["air"], COLOR["hybrid"], "#12B5CB", COLOR["hybrid"]]
    fig, ax = plt.subplots(figsize=(10, 5.8))
    bars = ax.bar(range(4), [abs(v) for v in values], bottom=bottoms, color=colors, width=.62)
    ax.plot([0, 1], [start, start], color="#98A2B3", ls="--", lw=1)
    ax.plot([1, 2], [start-electricity_saving, start-electricity_saving], color="#98A2B3", ls="--", lw=1)
    ax.plot([2, 3], [end, end], color="#98A2B3", ls="--", lw=1)
    text_vals = [f"${start/1000:,.0f}k", f"-${electricity_saving/1000:,.0f}k", f"-${water_saving/1000:,.1f}k", f"${end/1000:,.0f}k"]
    for i, (bar, txt) in enumerate(zip(bars, text_vals)):
        y = bar.get_y() + bar.get_height() + 18000
        ax.text(i, y, txt, ha="center", weight="bold", color=NAVY)
    ax.set_xticks(range(4), labels)
    ax.set_ylabel("Annual operating cost ($/year)")
    ax.set_title("How OASIS produces $179,120 in modeled annual savings", color=NAVY, fontsize=17)
    ax.grid(axis="y", alpha=.2)
    ax.set_ylim(0, start * 1.18)
    fig.tight_layout()
    save("09_operating_cost_waterfall.png")


def figure_10_dashboard(cfg, summaries):
    air, hyb = summaries["air"], summaries["hybrid"]
    cards = [
        ("45.8°C", "Peak IT temperature", "11.9°C below air"),
        ("1.253", "Power Usage Effectiveness", "0.250 below air"),
        ("59.5%", "Cooling-energy reduction", "1,410 MWh/year avoided"),
        ("96.7%", "Water-use reduction", "8,538 m³/year avoided"),
        ("$179,120", "Annual operating savings", "18.1% below air"),
        ("569 tCO₂e", "Annual emissions avoided", "16.6% below air"),
    ]
    # Replace display values with calculated values while keeping concise labels.
    cards[0] = (f"{hyb['peak_it_temperature_c']:.1f}°C", cards[0][1], f"{air['peak_it_temperature_c']-hyb['peak_it_temperature_c']:.1f}°C below air")
    cards[1] = (f"{hyb['pue']:.3f}", cards[1][1], f"{air['pue']-hyb['pue']:.3f} below air")
    cards[2] = (f"{100*(1-hyb['annual_cooling_energy_kwh']/air['annual_cooling_energy_kwh']):.1f}%", cards[2][1], f"{(air['annual_cooling_energy_kwh']-hyb['annual_cooling_energy_kwh'])/1000:,.0f} MWh/year avoided")
    cards[3] = (f"{100*(1-hyb['annual_water_l']/air['annual_water_l']):.1f}%", cards[3][1], f"{(air['annual_water_l']-hyb['annual_water_l'])/1000:,.0f} m³/year avoided")
    cards[4] = (f"${air['annual_operating_cost_usd']-hyb['annual_operating_cost_usd']:,.0f}", cards[4][1], f"{100*(1-hyb['annual_operating_cost_usd']/air['annual_operating_cost_usd']):.1f}% below air")
    cards[5] = (f"{(air['annual_carbon_kg_co2e']-hyb['annual_carbon_kg_co2e'])/1000:,.0f} tCO₂e", cards[5][1], f"{100*(1-hyb['annual_carbon_kg_co2e']/air['annual_carbon_kg_co2e']):.1f}% below air")
    fig, ax = plt.subplots(figsize=(13, 6.2))
    ax.axis("off")
    ax.text(.5, .95, "OASIS: modeled performance at a glance", transform=ax.transAxes, ha="center",
            fontsize=22, weight="bold", color=NAVY)
    ax.text(.5, .885, "Hybrid direct-to-chip + immersion cooling compared with conventional air cooling",
            transform=ax.transAxes, ha="center", fontsize=11, color="#667085")
    for k, (value, label, note) in enumerate(cards):
        row, col = divmod(k, 3)
        x, y = .045 + col*.32, .48 - row*.35
        fc = "#EAF5F1" if col != 1 else "#E8F1FB"
        ax.add_patch(FancyBboxPatch((x, y), .285, .27, transform=ax.transAxes,
                                    boxstyle="round,pad=.012,rounding_size=.025", fc=fc, ec="none"))
        ax.text(x+.1425, y+.185, value, transform=ax.transAxes, ha="center", va="center",
                fontsize=23, weight="bold", color=NAVY)
        ax.text(x+.1425, y+.105, label, transform=ax.transAxes, ha="center", va="center",
                fontsize=10.5, weight="bold", color="#344054")
        ax.text(x+.1425, y+.045, note, transform=ax.transAxes, ha="center", va="center",
                fontsize=9, color="#667085")
    ax.text(.5, .04, "Screening-model estimates based on editable assumptions; not prototype measurements.",
            transform=ax.transAxes, ha="center", fontsize=9.5, color="#667085")
    save("10_results_dashboard.png")


def write_tables(cfg, summaries, components):
    rows = []
    air = summaries["air"]
    for m in ORDER:
        s = summaries[m]
        rows.append({
            "model": SHORT[m],
            "local_heat_capture_pct": 100 * s["local_capture_fraction"],
            "peak_it_temperature_c": s["peak_it_temperature_c"],
            "peak_room_temperature_c": s["peak_room_temperature_c"],
            "pue": s["pue"],
            "annual_cooling_energy_mwh": s["annual_cooling_energy_kwh"] / 1000,
            "annual_facility_energy_mwh": s["annual_facility_energy_kwh"] / 1000,
            "annual_water_m3": s["annual_water_l"] / 1000,
            "annual_operating_cost_usd": s["annual_operating_cost_usd"],
            "annual_emissions_tco2e": s["annual_carbon_kg_co2e"] / 1000,
            "cooling_reduction_vs_air_pct": 100 * (1 - s["annual_cooling_energy_kwh"] / air["annual_cooling_energy_kwh"]),
            "water_reduction_vs_air_pct": 100 * (1 - s["annual_water_l"] / air["annual_water_l"]),
            "cost_reduction_vs_air_pct": 100 * (1 - s["annual_operating_cost_usd"] / air["annual_operating_cost_usd"]),
        })
    with (DATA / "detailed_model_comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    with (DATA / "annual_energy_components.csv").open("w", newline="", encoding="utf-8") as f:
        fieldnames = ["model", "component", "energy_mwh_per_year"]
        w = csv.DictWriter(f, fieldnames=fieldnames); w.writeheader()
        for m in ORDER:
            for component, value in components[m].items():
                w.writerow({"model": SHORT[m], "component": component, "energy_mwh_per_year": value})


def main():
    style()
    cfg, rows, summaries = baseline_data()
    figure_01_system_dynamics(cfg, rows, summaries)
    components = figure_02_energy_composition(cfg, summaries)
    figure_03_improvement_lollipop(summaries)
    figure_04_tradeoff_map(summaries)
    figure_05_hourly_power(rows)
    load_scalability(cfg)
    sensitivity(cfg, summaries)
    validation_convergence(cfg)
    figure_09_cost_waterfall(cfg, summaries)
    figure_10_dashboard(cfg, summaries)
    write_tables(cfg, summaries, components)
    print(f"Created 10 figures in {FIG}")


if __name__ == "__main__":
    main()
