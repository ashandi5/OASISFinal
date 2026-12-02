# OASIS Sustainability and Cost Analysis

## Executive finding

Under the shared 20-rack, 1 MW rated-load scenario, the OASIS hybrid model kept peak IT temperature at **45.8 °C**, achieved a modeled **PUE of 1.253**, and reduced modeled cooling electricity by **59.5%** relative to conventional air cooling.

> These values are screening-model estimates based on editable assumptions, not prototype measurements.

## Annual comparison

| Metric | Conventional air | Direct-to-chip | OASIS hybrid |
|---|---:|---:|---:|
| Peak IT temperature | 57.7 °C | 49.2 °C | 45.8 °C |
| Peak room temperature | 32.7 °C | 25.2 °C | 23.0 °C |
| PUE | 1.503 | 1.294 | 1.253 |
| Cooling electricity | 2,369 MWh | 1,200 MWh | 959 MWh |
| Total facility electricity | 8,860 MWh | 7,627 MWh | 7,387 MWh |
| Water use | 8,833 m³ | 1,473 m³ | 295 m³ |
| Electricity + water cost | $992,281 | $841,943 | $813,161 |
| Operational emissions | 3,420 tCO₂e | 2,944 tCO₂e | 2,851 tCO₂e |

## OASIS hybrid improvement relative to air cooling

- Peak IT temperature: **11.9 °C lower**
- Cooling electricity: **1,410 MWh/year lower (59.5%)**
- Total facility electricity: **1,473 MWh/year lower (16.6%)**
- Water use: **8,538 m³/year lower (96.7%)**
- Operating cost: **$179,120/year lower (18.1%)**
- Operational emissions: **569 tCO₂e/year lower (16.6%)**

## Interpretation and limitations

The modeled energy advantage comes from capturing heat close to its source and reducing fan and room-cooling demand. The modeled water advantage depends heavily on the assumed heat-rejection water intensities, which must be replaced with final equipment specifications before procurement claims are made.

A defensible payback period cannot yet be reported because the capital-cost premium for cold plates, tanks, coolant, CDUs, heat exchangers, installation, and maintenance has not been selected. Once known:

**Simple payback = hybrid capital-cost premium ÷ $179,120 modeled annual savings.**

## Validation conclusion

Overall numerical validation passed: **True**. The implementation passed an analytical RK4 benchmark, time-step convergence checks, finite and plausible temperature checks, the 85 °C design limit, and whole-system energy-closure checks. Experimental and CFD validation remain outside the no-build scope.
