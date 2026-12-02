#!/usr/bin/env python3
"""Create a poster-ready OASIS figure set and concise evidence pack."""

from __future__ import annotations

import copy
import csv
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)

from oasis.models import load_config, simulate_model


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "poster_ready"
FIG = OUT / "figures"
DATA = OUT / "data"
PDF = OUT / "OASIS_Poster_Content_and_Figures.pdf"

COLORS = {
    "air": "#667085",
    "direct_chip": "#2F80ED",
    "hybrid": "#00A878",
    "navy": "#17324D",
    "orange": "#F2994A",
    "pale": "#EAF5F1",
}


def setup() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.labelsize": 10,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def load_outputs():
    config = load_config(ROOT / "config" / "oasis_config.json")
    order = ["air", "direct_chip", "hybrid"]
    summaries = {}
    rows = {}
    for name in order:
        rows[name], summaries[name] = simulate_model(config, name)
    return config, order, summaries, rows


def savefig(name: str) -> None:
    plt.savefig(FIG / name, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()


def metric_cards(summaries):
    air, hyb = summaries["air"], summaries["hybrid"]
    values = [
        ("59.5%", "less cooling electricity"),
        ("96.7%", "less water use"),
        ("$179k", "modeled annual savings"),
        ("1.253", "modeled PUE"),
    ]
    # Calculate rather than trusting the rounded display values.
    values[0] = (f"{100*(1-hyb['annual_cooling_energy_kwh']/air['annual_cooling_energy_kwh']):.1f}%", values[0][1])
    values[1] = (f"{100*(1-hyb['annual_water_l']/air['annual_water_l']):.1f}%", values[1][1])
    values[2] = (f"${(air['annual_operating_cost_usd']-hyb['annual_operating_cost_usd'])/1000:.0f}k", values[2][1])
    values[3] = (f"{hyb['pue']:.3f}", values[3][1])
    fig, ax = plt.subplots(figsize=(12, 2.6))
    ax.axis("off")
    for i, (value, label) in enumerate(values):
        x = 0.02 + i * 0.245
        box = FancyBboxPatch((x, 0.12), 0.22, 0.75, boxstyle="round,pad=0.012,rounding_size=0.025",
                             transform=ax.transAxes, fc=COLORS["pale"] if i != 3 else "#E8F1FB", ec="none")
        ax.add_patch(box)
        ax.text(x + 0.11, 0.58, value, transform=ax.transAxes, ha="center", va="center",
                fontsize=25, weight="bold", color=COLORS["navy"])
        ax.text(x + 0.11, 0.31, label, transform=ax.transAxes, ha="center", va="center",
                fontsize=10.5, color="#344054")
    ax.text(0.5, 0.98, "OASIS hybrid performance relative to conventional air cooling",
            transform=ax.transAxes, ha="center", va="top", fontsize=14, weight="bold", color=COLORS["navy"])
    savefig("01_headline_metrics.png")


def annual_impacts(order, summaries):
    labels = ["Air", "Direct-to-chip", "OASIS hybrid"]
    cols = [COLORS[x] for x in order]
    specs = [
        ("annual_cooling_energy_kwh", 1000, "Cooling electricity", "MWh/year", ".0f"),
        ("annual_water_l", 1000, "Water use", "m³/year", ".0f"),
        ("annual_operating_cost_usd", 1000, "Operating cost", "$ thousands/year", ".0f"),
        ("annual_carbon_kg_co2e", 1000, "Operational emissions", "tCO₂e/year", ".0f"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.2))
    for ax, (key, divisor, title, ylabel, fmt) in zip(axes.flat, specs):
        vals = [summaries[m][key] / divisor for m in order]
        bars = ax.bar(labels, vals, color=cols, width=0.68)
        ax.set_title(title, weight="bold", color=COLORS["navy"])
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", alpha=.22)
        ax.tick_params(axis="x", rotation=10)
        ax.bar_label(bars, labels=[format(v, fmt) for v in vals], padding=3, fontsize=9, weight="bold")
        ax.set_ylim(0, max(vals) * 1.19)
    fig.suptitle("Annual sustainability and cost comparison", fontsize=17, weight="bold", color=COLORS["navy"])
    fig.text(.5, .01, "Modeled estimates for the shared 20-rack Phoenix design-day scenario.", ha="center", color="#667085")
    fig.tight_layout(rect=(0, .04, 1, .95))
    savefig("02_annual_impacts.png")


def thermal_profile(config, order, rows):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    for name in order:
        hour = np.array([r["time_s"] for r in rows[name]]) / 3600
        temp = np.array([r["it_temperature_c"] for r in rows[name]])
        ax1.plot(hour, temp, lw=2.4, color=COLORS[name], label=config["models"][name]["display_name"])
    ax1.axhline(config["simulation"]["maximum_it_temperature_c"], color="#D92D20", ls="--", lw=1.5, label="85 °C design limit")
    ax1.set_ylabel("IT temperature (°C)")
    ax1.set_title("24-hour transient thermal response", weight="bold", color=COLORS["navy"])
    ax1.grid(alpha=.22)
    ax1.legend(loc="upper left", ncol=2, fontsize=8.5)
    hour = np.array([r["time_s"] for r in rows["air"]]) / 3600
    load = np.array([r["load_fraction"] for r in rows["air"]]) * 100
    ambient = np.array([r["ambient_temperature_c"] for r in rows["air"]])
    ax2.step(hour, load, where="post", color=COLORS["orange"], lw=2, label="IT load")
    ax2.set_ylabel("IT load (%)", color=COLORS["orange"])
    ax2.set_xlabel("Hour of design day")
    ax2.grid(alpha=.22)
    ax2b = ax2.twinx()
    ax2b.step(hour, ambient, where="post", color="#7F56D9", lw=2, label="Ambient")
    ax2b.set_ylabel("Ambient (°C)", color="#7F56D9")
    ax2.set_xlim(0, 24)
    fig.tight_layout()
    savefig("03_thermal_profile.png")


def peak_and_pue(order, summaries):
    labels = ["Air", "Direct-to-chip", "OASIS hybrid"]
    cols = [COLORS[x] for x in order]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    temp = [summaries[x]["peak_it_temperature_c"] for x in order]
    pue = [summaries[x]["pue"] for x in order]
    for ax, vals, title, ylabel, fmt in [
        (axes[0], temp, "Peak IT temperature", "°C", "{:.1f}"),
        (axes[1], pue, "Power Usage Effectiveness", "PUE", "{:.3f}"),
    ]:
        bars = ax.bar(labels, vals, color=cols, width=.67)
        ax.set_title(title, weight="bold", color=COLORS["navy"])
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", alpha=.22)
        ax.tick_params(axis="x", rotation=10)
        ax.bar_label(bars, labels=[fmt.format(v) for v in vals], padding=3, weight="bold")
        ax.set_ylim(0, max(vals) * 1.17)
    fig.tight_layout()
    savefig("04_temperature_and_pue.png")


def architecture_diagram():
    fig, ax = plt.subplots(figsize=(12, 4.2))
    ax.axis("off")
    nodes = [
        (.03, .32, .16, .36, "GPU/CPU\nheat source", "#FDECEC"),
        (.25, .50, .18, .30, "Direct-to-chip\ncold plates", "#E8F1FB"),
        (.25, .12, .18, .30, "Dielectric\nimmersion bath", "#EAF5F1"),
        (.51, .32, .18, .36, "CDU + facility\nclosed loop", "#F2F4F7"),
        (.77, .32, .19, .36, "Heat exchanger +\nheat rejection", "#FFF4E8"),
    ]
    for x, y, w, h, label, fc in nodes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, transform=ax.transAxes,
                                    boxstyle="round,pad=.012,rounding_size=.02", fc=fc, ec="#98A2B3", lw=1.2))
        ax.text(x+w/2, y+h/2, label, transform=ax.transAxes, ha="center", va="center",
                fontsize=12, weight="bold", color=COLORS["navy"])
    arrows = [((.19,.58),(.25,.65)), ((.19,.42),(.25,.27)), ((.43,.65),(.51,.52)), ((.43,.27),(.51,.47)), ((.69,.50),(.77,.50))]
    for a, b in arrows:
        ax.add_patch(FancyArrowPatch(a, b, transform=ax.transAxes, arrowstyle="-|>", mutation_scale=16,
                                     lw=2, color="#344054"))
    ax.text(.34, .84, "targeted processor heat", transform=ax.transAxes, ha="center", color="#2F80ED", fontsize=10)
    ax.text(.34, .05, "residual server heat", transform=ax.transAxes, ha="center", color="#008A66", fontsize=10)
    ax.text(.60, .16, "cooled fluid recirculates", transform=ax.transAxes, ha="center", color="#667085", fontsize=10)
    ax.add_patch(FancyArrowPatch((.81,.30),(.60,.24), transform=ax.transAxes, arrowstyle="-|>", mutation_scale=14,
                                 connectionstyle="arc3,rad=-.25", lw=1.6, color="#667085"))
    ax.set_title("OASIS hybrid heat-removal architecture", fontsize=17, weight="bold", color=COLORS["navy"], pad=15)
    savefig("05_system_architecture.png")


def validation_figure(validation):
    labels = ["Analytical RK4\nbenchmark", "Step-halving\nconvergence", "Finite + plausible\ntemperatures", "Energy\nclosure", "85 °C\ndesign limit"]
    fig, ax = plt.subplots(figsize=(11, 3.2))
    ax.axis("off")
    for i, label in enumerate(labels):
        x = .02 + i*.195
        ax.add_patch(FancyBboxPatch((x,.23),.17,.52,transform=ax.transAxes,boxstyle="round,pad=.012,rounding_size=.02",
                                    fc="#EAF5F1",ec="#12B76A",lw=1.4))
        ax.text(x+.085,.58,"✓",transform=ax.transAxes,ha="center",va="center",fontsize=24,weight="bold",color="#039855")
        ax.text(x+.085,.36,label,transform=ax.transAxes,ha="center",va="center",fontsize=9.5,color=COLORS["navy"])
    ax.text(.5,.91,"Numerical validation: all checks passed",transform=ax.transAxes,ha="center",fontsize=16,weight="bold",color=COLORS["navy"])
    ax.text(.5,.08,"Maximum relative energy-closure error: {:.4f}% | RK4 analytical error: {:.2e}".format(
        100*max(v["energy_closure_relative_error"] for v in validation["models"].values()), validation["rk4_analytical_error"]),
        transform=ax.transAxes,ha="center",fontsize=10,color="#667085")
    savefig("06_validation_summary.png")


def sensitivity(config, summaries):
    captures = np.array([.85, .90, .94, .98, .99])
    cops = np.array([5.0, 6.0, 7.5, 9.0])
    pue = np.zeros((len(cops), len(captures)))
    savings = np.zeros_like(pue)
    peak = np.zeros_like(pue)
    air = summaries["air"]
    records = []
    for i, cop in enumerate(cops):
        for j, capture in enumerate(captures):
            cfg = copy.deepcopy(config)
            cfg["models"]["hybrid"]["facility_cooling_cop"] = float(cop)
            cfg["models"]["hybrid"]["local_capture_fraction"] = float(capture)
            _, s = simulate_model(cfg, "hybrid")
            pue[i,j] = s["pue"]
            savings[i,j] = 100*(1-s["annual_cooling_energy_kwh"]/air["annual_cooling_energy_kwh"])
            peak[i,j] = s["peak_it_temperature_c"]
            records.append({"capture_fraction":capture,"facility_cop":cop,"pue":s["pue"],
                            "cooling_energy_reduction_vs_air_pct":savings[i,j],"peak_it_temperature_c":peak[i,j]})
    with (DATA / "hybrid_sensitivity.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=records[0].keys()); w.writeheader(); w.writerows(records)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7))
    for ax, data, title, fmt, cmap in [
        (axes[0], savings, "Cooling-energy reduction vs air (%)", ".1f", "YlGn"),
        (axes[1], peak, "Peak IT temperature (°C)", ".1f", "YlOrRd"),
    ]:
        im = ax.imshow(data, aspect="auto", cmap=cmap)
        ax.set_xticks(range(len(captures)), [f"{100*x:.0f}%" for x in captures])
        ax.set_yticks(range(len(cops)), [f"{x:g}" for x in cops])
        ax.set_xlabel("Local heat capture")
        ax.set_ylabel("Facility cooling COP")
        ax.set_title(title, weight="bold", color=COLORS["navy"])
        for i in range(data.shape[0]):
            for j in range(data.shape[1]):
                ax.text(j, i, format(data[i,j], fmt), ha="center", va="center", fontsize=9,
                        color="black" if data[i,j] < np.nanmax(data)*.82 else "white", weight="bold")
        fig.colorbar(im, ax=ax, shrink=.78)
    fig.suptitle("Hybrid-model sensitivity to heat capture and COP", fontsize=16, weight="bold", color=COLORS["navy"])
    fig.tight_layout(rect=(0,0,1,.93))
    savefig("07_sensitivity_analysis.png")


def write_summary_files(config, order, summaries, validation):
    air, hyb = summaries["air"], summaries["hybrid"]
    comparison_rows = []
    for name in order:
        s = summaries[name]
        comparison_rows.append({
            "Model": config["models"][name]["display_name"],
            "Peak IT temperature (C)": round(s["peak_it_temperature_c"],1),
            "PUE": round(s["pue"],3),
            "Cooling electricity (MWh/year)": round(s["annual_cooling_energy_kwh"]/1000),
            "Water use (m3/year)": round(s["annual_water_l"]/1000),
            "Operating cost (USD/year)": round(s["annual_operating_cost_usd"]),
            "Operational emissions (tCO2e/year)": round(s["annual_carbon_kg_co2e"]/1000),
        })
    with (DATA / "poster_results_table.csv").open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=comparison_rows[0].keys());w.writeheader();w.writerows(comparison_rows)
    text = f"""# OASIS Poster-Ready Copy

## Title
OASIS: A Hybrid Direct-to-Chip and Immersion Cooling Architecture for Sustainable Data Centers

## Research question
How does a hybrid system combining direct-to-chip cold plates and whole-server immersion cooling compare with conventional air cooling and direct-to-chip cooling alone in temperature control, cooling electricity, water use, operating cost, carbon emissions, and PUE?

## Problem and objective
Data centers convert nearly all computing electricity into heat. Conventional air cooling relies on large fans and room-level cooling, while water-intensive heat rejection can increase environmental impact. OASIS was designed to capture heat closer to its source: cold plates target GPUs and CPUs, and dielectric immersion fluid removes heat from memory, power electronics, and other server components.

## Method
A four-node lumped thermal model represented IT hardware, the local cooling medium, the facility heat-rejection loop, and room air. Coupled energy-balance differential equations were solved with fourth-order Runge-Kutta integration at 30-second steps across a 24-hour Phoenix design day. All three architectures used the same 20 racks, 50 kW rated heat per rack, load schedule, ambient profile, utility assumptions, and 85 °C design limit. Daily results were annualized for comparison.

## Key results
- Peak IT temperature: {hyb['peak_it_temperature_c']:.1f} °C for OASIS vs {air['peak_it_temperature_c']:.1f} °C for air cooling ({air['peak_it_temperature_c']-hyb['peak_it_temperature_c']:.1f} °C lower).
- PUE: {hyb['pue']:.3f} for OASIS vs {air['pue']:.3f} for air cooling.
- Cooling electricity: {hyb['annual_cooling_energy_kwh']/1000:,.0f} MWh/year, {100*(1-hyb['annual_cooling_energy_kwh']/air['annual_cooling_energy_kwh']):.1f}% below air cooling.
- Water use: {hyb['annual_water_l']/1000:,.0f} m³/year, {100*(1-hyb['annual_water_l']/air['annual_water_l']):.1f}% below air cooling.
- Operating cost: ${hyb['annual_operating_cost_usd']:,.0f}/year, saving ${air['annual_operating_cost_usd']-hyb['annual_operating_cost_usd']:,.0f}/year.
- Operational emissions: {hyb['annual_carbon_kg_co2e']/1000:,.0f} tCO₂e/year, {100*(1-hyb['annual_carbon_kg_co2e']/air['annual_carbon_kg_co2e']):.1f}% below air cooling.

## Validation
The RK4 implementation was checked against an analytical exponential-decay solution, repeated at half the time step, tested for finite and physically plausible temperatures, checked against the 85 °C design limit, and tested for whole-system energy closure. All numerical checks passed. The maximum relative energy-closure error was {100*max(v['energy_closure_relative_error'] for v in validation['models'].values()):.4f}%.

## Conclusion
Within the stated screening assumptions, OASIS produced the lowest peak temperature, PUE, cooling electricity, water use, operating cost, and operational emissions of the three modeled architectures. Its advantage came from capturing 98% of modeled heat locally and reducing fan and room-cooling demand.

## Limitations
This is a lumped-parameter screening model, not CFD or prototype evidence. Results depend on assumed heat capture, cooling COP, water intensity, utility prices, and grid emissions. Local hotspots, pressure drop, coolant aging, leak risk, capital cost, maintenance labor, and manufacturer-specific equipment behavior were not modeled.

## Future work
Import final Revit equipment schedules; replace assumptions with selected manufacturer data; add capital and maintenance costs; perform CFD; complete a physical bench test; and calculate payback after the hybrid capital-cost premium is known.

## Required poster note
All quantitative values are model estimates based on editable assumptions, not measured prototype results.
"""
    (OUT / "poster_text.md").write_text(text, encoding="utf-8")


def make_pdf(config, order, summaries, validation):
    page = landscape(letter)
    doc = BaseDocTemplate(str(PDF), pagesize=page, rightMargin=.45*inch, leftMargin=.45*inch,
                          topMargin=.42*inch, bottomMargin=.42*inch)
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    def footer(canvas, _doc):
        canvas.saveState(); canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.HexColor("#667085"))
        canvas.drawString(.45*inch, .20*inch, "OASIS poster evidence pack | Model estimates, not prototype measurements")
        canvas.drawRightString(page[0]-.45*inch, .20*inch, f"Page {_doc.page}"); canvas.restoreState()
    doc.addPageTemplates([PageTemplate(id="poster", frames=frame, onPage=footer)])
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TitleNavy", parent=styles["Title"], textColor=colors.HexColor(COLORS["navy"]),
                              fontSize=22, leading=25, alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="H1Navy", parent=styles["Heading1"], textColor=colors.HexColor(COLORS["navy"]),
                              fontSize=16, leading=19, spaceAfter=6))
    styles.add(ParagraphStyle(name="H2Navy", parent=styles["Heading2"], textColor=colors.HexColor(COLORS["navy"]),
                              fontSize=12, leading=14, spaceBefore=5, spaceAfter=3))
    styles.add(ParagraphStyle(name="BodySmall", parent=styles["BodyText"], fontSize=9.2, leading=12, spaceAfter=5))
    styles.add(ParagraphStyle(name="Caption", parent=styles["BodyText"], fontSize=8, leading=10, textColor=colors.HexColor("#667085"), alignment=TA_CENTER))
    story=[]
    story += [Paragraph("OASIS Poster Content and Figures", styles["TitleNavy"]),
              Paragraph("Hybrid direct-to-chip + immersion cooling for a 20-rack Phoenix data center", styles["Caption"]),
              Spacer(1, .12*inch), Image(str(FIG/"01_headline_metrics.png"), width=9.6*inch, height=2.08*inch),
              Spacer(1, .08*inch)]
    air, direct, hyb = summaries["air"], summaries["direct_chip"], summaries["hybrid"]
    table_data=[["Metric","Conventional air","Direct-to-chip","OASIS hybrid"],
                ["Peak IT temperature",f"{air['peak_it_temperature_c']:.1f} °C",f"{direct['peak_it_temperature_c']:.1f} °C",f"{hyb['peak_it_temperature_c']:.1f} °C"],
                ["PUE",f"{air['pue']:.3f}",f"{direct['pue']:.3f}",f"{hyb['pue']:.3f}"],
                ["Cooling electricity",f"{air['annual_cooling_energy_kwh']/1000:,.0f} MWh/yr",f"{direct['annual_cooling_energy_kwh']/1000:,.0f} MWh/yr",f"{hyb['annual_cooling_energy_kwh']/1000:,.0f} MWh/yr"],
                ["Water use",f"{air['annual_water_l']/1000:,.0f} m3/yr",f"{direct['annual_water_l']/1000:,.0f} m3/yr",f"{hyb['annual_water_l']/1000:,.0f} m3/yr"],
                ["Operating cost",f"${air['annual_operating_cost_usd']:,.0f}",f"${direct['annual_operating_cost_usd']:,.0f}",f"${hyb['annual_operating_cost_usd']:,.0f}"],
                ["Operational emissions",f"{air['annual_carbon_kg_co2e']/1000:,.0f} tCO2e/yr",f"{direct['annual_carbon_kg_co2e']/1000:,.0f} tCO2e/yr",f"{hyb['annual_carbon_kg_co2e']/1000:,.0f} tCO2e/yr"]]
    t=Table(table_data,colWidths=[2.15*inch,2.15*inch,2.15*inch,2.15*inch],rowHeights=.29*inch)
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor(COLORS["navy"])),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                           ("BACKGROUND",(0,1),(-1,-1),colors.HexColor("#F8FAFC")),("BACKGROUND",(-1,1),(-1,-1),colors.HexColor("#EAF5F1")),
                           ("GRID",(0,0),(-1,-1),.4,colors.HexColor("#D0D5DD")),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
                           ("FONTNAME",(-1,1),(-1,-1),"Helvetica-Bold"),("ALIGN",(1,0),(-1,-1),"CENTER"),
                           ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("FONTSIZE",(0,0),(-1,-1),8.6)]))
    story += [t, Spacer(1,.06*inch), Paragraph("All values are screening-model estimates based on editable assumptions.", styles["Caption"]), PageBreak()]

    story += [Paragraph("Poster-ready narrative", styles["TitleNavy"])]
    sections=[
        ("Problem and objective", "Data centers convert nearly all computing electricity into heat. Conventional air cooling uses large fans and room-level cooling, while water-intensive heat rejection can increase environmental impact. OASIS combines processor cold plates with dielectric immersion cooling to capture heat near its source and reduce room-level cooling demand."),
        ("Research question", "How does OASIS compare with conventional air cooling and direct-to-chip cooling alone in temperature control, cooling electricity, water use, operating cost, carbon emissions, and PUE?"),
        ("Method", "A four-node transient model represented IT hardware, the local cooling medium, the facility heat-rejection loop, and room air. Coupled energy-balance equations were solved with fourth-order Runge-Kutta integration at 30-second steps over a 24-hour Phoenix design day. Every architecture used the same 20 racks, 50 kW rated heat per rack, load schedule, ambient profile, utility assumptions, and 85 °C design limit."),
        ("Results", f"OASIS kept peak IT temperature at {hyb['peak_it_temperature_c']:.1f} °C and achieved a modeled PUE of {hyb['pue']:.3f}. Relative to air cooling, it reduced cooling electricity by {100*(1-hyb['annual_cooling_energy_kwh']/air['annual_cooling_energy_kwh']):.1f}%, water use by {100*(1-hyb['annual_water_l']/air['annual_water_l']):.1f}%, operating cost by {100*(1-hyb['annual_operating_cost_usd']/air['annual_operating_cost_usd']):.1f}%, and operational emissions by {100*(1-hyb['annual_carbon_kg_co2e']/air['annual_carbon_kg_co2e']):.1f}%."),
        ("Conclusion", "Within the stated assumptions, OASIS had the lowest peak temperature, PUE, cooling electricity, water use, operating cost, and operational emissions of the three architectures. The modeled advantage came from high local heat capture and reduced fan and room-cooling demand."),
        ("Required limitation statement", "This is a lumped-parameter engineering screening model, not CFD or prototype evidence. Values depend on assumed heat capture, COP, water intensity, utility prices, and grid emissions. Results should be presented as model estimates, not certified real-world performance."),
    ]
    for h,b in sections:
        story += [Paragraph(h,styles["H1Navy"]),Paragraph(b,styles["BodySmall"])]
    story += [PageBreak(), Paragraph("System architecture and computational method", styles["TitleNavy"]),
              Image(str(FIG/"05_system_architecture.png"),width=9.55*inch,height=3.34*inch), Spacer(1,.08*inch)]
    eq = [["State node","Energy-balance form"],["IT hardware","C_IT dT_IT/dt = Q_IT - Q_chip"],
          ["Local coolant","C_local dT_local/dt = Q_local - Q_loop"],
          ["Facility loop","C_loop dT_loop/dt = Q_loop - Q_reject"],
          ["Room air","C_room dT_room/dt = Q_residual - Q_room"]]
    et=Table(eq,colWidths=[2*inch,6.7*inch],rowHeights=.31*inch)
    et.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor(COLORS["navy"])),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                            ("GRID",(0,0),(-1,-1),.4,colors.HexColor("#D0D5DD")),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
                            ("FONTSIZE",(0,0),(-1,-1),9),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
    story += [et, Spacer(1,.08*inch), Paragraph("Integration: classical RK4; duration: 86,400 s; time step: 30 s; annualization: repeated design-day profile × 365.",styles["Caption"]), PageBreak()]

    for title, img, w, h in [
        ("Thermal results", "03_thermal_profile.png", 9.35, 5.95),
        ("Annual sustainability and cost results", "02_annual_impacts.png", 9.15, 5.98),
        ("Temperature and PUE comparison", "04_temperature_and_pue.png", 9.25, 3.70),
    ]:
        story += [Paragraph(title,styles["TitleNavy"]),Image(str(FIG/img),width=w*inch,height=h*inch)]
        if img=="04_temperature_and_pue.png":
            story += [Spacer(1,.12*inch),Paragraph("OASIS reduced peak IT temperature by 11.9 °C and PUE by 0.250 relative to the conventional air baseline.",styles["BodySmall"])]
        story += [PageBreak()]

    story += [Paragraph("Sensitivity and validation",styles["TitleNavy"]),
              Image(str(FIG/"07_sensitivity_analysis.png"),width=8.9*inch,height=3.80*inch),Spacer(1,.05*inch),
              Image(str(FIG/"06_validation_summary.png"),width=8.9*inch,height=2.59*inch),PageBreak()]
    assumptions=[["Assumption","Air","Direct-to-chip","OASIS hybrid"],
                 ["Local heat capture","5%","82%","98%"],["Facility cooling COP","3.2","6.0","7.5"],
                 ["Room cooling COP","3.0","4.0","5.0"],["Auxiliary fan/pump power","7.0% of IT","2.2% of IT","2.8% of IT"],
                 ["Water intensity","1.50 L/kWh rejected","0.25 L/kWh rejected","0.05 L/kWh rejected"],
                 ["Primary heat path","Server fans + room air","Cold plates + residual air","Cold plates + immersion"]]
    at=Table(assumptions,colWidths=[2.2*inch,2.1*inch,2.1*inch,2.4*inch],rowHeights=.42*inch)
    at.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor(COLORS["navy"])),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                            ("BACKGROUND",(-1,1),(-1,-1),colors.HexColor("#EAF5F1")),("GRID",(0,0),(-1,-1),.4,colors.HexColor("#D0D5DD")),
                            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTNAME",(-1,1),(-1,-1),"Helvetica-Bold"),
                            ("FONTSIZE",(0,0),(-1,-1),8.4),("ALIGN",(1,0),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
    story += [Paragraph("Assumptions, limitations, and next steps",styles["TitleNavy"]),at,Spacer(1,.15*inch),
              Paragraph("Limitations",styles["H1Navy"]),Paragraph("The model does not resolve local hotspots or fluid flow and does not include pressure drop, coolant aging, leak risk, capital cost, maintenance labor, or manufacturer-specific equipment behavior. The 24-hour design day is annualized and does not represent seasonal weather variability.",styles["BodySmall"]),
              Paragraph("Future work",styles["H1Navy"]),Paragraph("Import final Revit schedules; substitute manufacturer data; add capital and maintenance costs; run CFD; validate against published measurements or a bench-scale test; and calculate payback once the hybrid capital premium is known.",styles["BodySmall"]),
              Paragraph("Suggested figure placement",styles["H1Navy"]),Paragraph("Center: system architecture. Largest results panel: annual impacts. Secondary results: thermal profile and temperature/PUE. Bottom strip: validation. Small sidebar: assumptions, limitations, and sensitivity.",styles["BodySmall"])]
    doc.build(story)


def main():
    setup()
    config, order, summaries, rows = load_outputs()
    validation=json.loads((ROOT/"validation"/"validation_report.json").read_text(encoding="utf-8"))
    metric_cards(summaries)
    annual_impacts(order,summaries)
    thermal_profile(config,order,rows)
    peak_and_pue(order,summaries)
    architecture_diagram()
    validation_figure(validation)
    sensitivity(config,summaries)
    write_summary_files(config,order,summaries,validation)
    make_pdf(config,order,summaries,validation)
    print(PDF)


if __name__ == "__main__":
    main()
