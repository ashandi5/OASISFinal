# OASIS Poster Content

## Title

**OASIS: A Hybrid Direct-to-Chip and Immersion Cooling Architecture for Sustainable Data Centers**

## Subtitle

Computational comparison of conventional air cooling, direct-to-chip liquid cooling, and a hybrid cold-plate plus immersion system.

## Problem

Data centers convert nearly all electricity used by computing hardware into heat. Conventional systems remove this heat through server fans and room-level air conditioning, which can consume substantial electricity and water. As rack power density increases, air cooling also becomes less effective at removing heat directly from GPUs, CPUs, memory, and power electronics.

## Research Question

How does a hybrid system combining direct-to-chip cold plates and whole-server immersion cooling compare with conventional air cooling and direct-to-chip cooling alone in temperature control, cooling electricity, water use, operating cost, carbon emissions, and Power Usage Effectiveness?

## Objective

Design and computationally evaluate OASIS, a hybrid cooling architecture that uses cold plates for high-heat processors and dielectric immersion fluid for the remaining server components. Compare OASIS with two alternative cooling methods under the same computing load, weather profile, and facility assumptions.

## Proposed System

OASIS removes heat through two complementary paths. Direct-to-chip cold plates capture concentrated heat from GPUs and CPUs. Dielectric immersion fluid absorbs heat from memory, power electronics, storage, and other server components. Both paths transfer heat to a closed facility loop, which carries it to a heat exchanger before the cooled fluid is recirculated.

## Computational Method

A four-node transient thermal model represented IT hardware, the local cooling medium, the facility heat-rejection loop, and room air. Coupled energy-balance differential equations were solved using a fourth-order Runge-Kutta method with a 30-second time step over a 24-hour Phoenix design day. Each architecture used the same 20 racks, 50 kW rated heat per rack, computing-load profile, ambient-temperature profile, electricity price, water price, grid-emissions factor, and 85°C design limit. Daily energy results were annualized for comparison.

### Core Equations

\[
C_{IT}\frac{dT_{IT}}{dt}=Q_{IT}-Q_{chip}
\]

\[
C_{local}\frac{dT_{local}}{dt}=Q_{local}-Q_{loop}
\]

\[
C_{loop}\frac{dT_{loop}}{dt}=Q_{loop}-Q_{reject}
\]

\[
C_{room}\frac{dT_{room}}{dt}=Q_{residual}-Q_{room\ cooling}
\]

## Models Compared

| Model | Primary heat-removal path | Assumed local heat capture | Main tradeoff |
|---|---|---:|---|
| Conventional air | Server fans, room air, and CRAC cooling | 5% | Familiar design but greatest fan and room-cooling demand |
| Direct-to-chip | GPU and CPU cold plates with residual air cooling | 82% | Efficient processor cooling but non-processor heat remains in the room |
| OASIS hybrid | Cold plates plus dielectric immersion fluid | 98% | Greatest local heat capture but higher equipment and maintenance complexity |

## Results

Under the shared 20-rack scenario, OASIS produced the strongest modeled performance across every evaluated measure:

- **Peak IT temperature:** 45.8°C, compared with 49.2°C for direct-to-chip cooling and 57.7°C for air cooling.
- **Power Usage Effectiveness:** 1.253, compared with 1.294 and 1.503.
- **Cooling electricity:** 959 MWh/year, a 59.5% reduction from air cooling.
- **Total facility electricity:** 7,387 MWh/year, a 16.6% reduction from air cooling.
- **Water use:** 295 m³/year, a 96.7% reduction from air cooling.
- **Operating cost:** $813,161/year, saving approximately $179,120/year.
- **Operational emissions:** 2,851 tCO₂e/year, avoiding approximately 569 tCO₂e/year.

## Interpretation

The largest efficiency improvement came from capturing heat close to its source. Air cooling transferred most heat into the room, increasing fan and room-cooling demand. Direct-to-chip cooling removed processor heat effectively but left residual heat from other components. OASIS captured both processor and non-processor heat locally, reducing the thermal load placed on the data-center room.

The model also indicates that the OASIS advantage remains across the evaluated computing-load range. Sensitivity testing showed that cooling performance depends strongly on local heat capture and facility-loop COP, but OASIS continued to outperform the air-cooling baseline across the tested combinations.

## Validation

The RK4 solver was compared with an analytical exponential-decay solution and repeated using progressively smaller time steps. Every model produced finite and physically plausible temperatures, remained below the 85°C design limit, and passed whole-system energy-closure checks. The maximum relative energy-closure error was approximately 0.0019%.

## Conclusion

Within the stated engineering assumptions, OASIS achieved the lowest temperature, PUE, electricity consumption, water use, operating cost, and carbon emissions of the three architectures. Combining targeted cold plates with immersion cooling reduced dependence on energy-intensive room-level air cooling and provided the best modeled performance for high-density computing.

## Limitations

This study is a lumped-parameter engineering screening model, not a CFD simulation or physical prototype. Results depend on assumed heat-capture fractions, cooling COP, water intensity, utility prices, and grid emissions. The model does not resolve localized hotspots, fluid velocity, pressure drop, coolant aging, leak risk, capital cost, maintenance labor, or manufacturer-specific equipment behavior. Annual values are based on a repeated 24-hour design-day profile and therefore do not represent seasonal weather variation.

## Future Work

- Import final equipment quantities and heat loads from the Revit model.
- Replace screening assumptions with selected manufacturer specifications.
- Add pump curves, pressure losses, coolant properties, and heat-exchanger sizing.
- Perform CFD analysis to examine fluid flow and localized hotspots.
- Add capital cost, maintenance cost, and lifecycle environmental impacts.
- Validate the thermal model using published measurements or a bench-scale test.
- Calculate payback after the hybrid system's capital-cost premium is known.

## Required Poster Note

**All quantitative results are model estimates based on editable engineering assumptions, not measured prototype performance.**

## Recommended Figure Selection

If the poster can only fit five figures, use:

1. `10_results_dashboard.png` for the headline results.
2. `01_system_dynamics.png` for the thermal simulation.
3. `02_energy_composition.png` for the energy explanation.
4. `04_sustainability_tradeoff_map.png` for the combined environmental comparison.
5. `08_numerical_validation.png` for validation evidence.

If there is additional space, add `07_capture_cop_sensitivity.png` and `06_load_scalability.png`.

## Figure Captions

### Figure 1: System Dynamics

Transient temperatures, thermal-node behavior, and applied load conditions across the 24-hour Phoenix design day. OASIS maintained the lowest IT and room temperatures under the same computing load.

### Figure 2: Energy Composition

Annual facility-electricity breakdown. IT computing demand was shared across the models, while differences in cooling electricity and UPS losses changed total facility consumption.

### Figure 3: Performance Improvements

Percentage reduction achieved by OASIS relative to conventional air cooling. The largest modeled improvement occurred in annual water use.

### Figure 4: Sustainability Tradeoff Map

Comparison of annual operating cost, operational emissions, water use, and peak IT temperature. A lower-left position represents better combined economic and environmental performance.

### Figure 5: Hourly Power Demand

Cooling and total facility power across the design day. OASIS reduced cooling demand during both moderate-load and peak-load periods.

### Figure 6: Load Scalability

Peak IT temperature and PUE across multiple computing-load levels. OASIS retained the best thermal and energy performance throughout the tested range.

### Figure 7: Sensitivity Analysis

Effect of local heat-capture fraction and facility cooling COP on cooling-energy reduction, peak IT temperature, and PUE. Results remain dependent on equipment performance assumptions.

### Figure 8: Numerical Validation

RK4 time-step convergence and whole-system energy-closure error. All three implementations passed the numerical validation criteria.

### Figure 9: Operating-Cost Waterfall

Breakdown of the modeled $179,120 annual operating-cost reduction into electricity and water savings.

### Figure 10: Results Dashboard

Summary of the primary modeled OASIS results relative to conventional air cooling.
