# OASIS Data Center Cooling Study

OASIS is a reproducible engineering-screening workflow for comparing three data-center cooling architectures:

1. Conventional air cooling
2. Direct-to-chip liquid cooling
3. OASIS hybrid direct-to-chip plus immersion cooling

The project models a 20-rack Phoenix data center over a 24-hour design day using a four-node transient thermal system and fourth-order Runge-Kutta integration. It compares peak temperature, cooling electricity, total facility electricity, water consumption, operating cost, operational carbon emissions, and Power Usage Effectiveness.

![OASIS results dashboard](poster/figures/10_results_dashboard.png)

## Main modeled results

| Metric | Air cooling | Direct-to-chip | OASIS hybrid |
|---|---:|---:|---:|
| Peak IT temperature | 57.7°C | 49.2°C | 45.8°C |
| PUE | 1.503 | 1.294 | 1.253 |
| Cooling electricity | 2,369 MWh/year | 1,200 MWh/year | 959 MWh/year |
| Water use | 8,833 m³/year | 1,473 m³/year | 295 m³/year |
| Operating cost | $992,281/year | $841,943/year | $813,161/year |
| Operational emissions | 3,420 tCO₂e/year | 2,944 tCO₂e/year | 2,851 tCO₂e/year |

Relative to conventional air cooling, the OASIS model reduced cooling electricity by 59.5%, water use by 96.7%, operating cost by 18.1%, and operational emissions by 16.6%.

## Repository structure

```text
config/                 Editable model and economic assumptions
oasis/                  RK4 solver and thermal-model implementation
scripts/                Simulation, comparison, validation, and figure scripts
tests/                  Unit tests
results/                Simulation summaries, time series, and analysis
validation/             Numerical-validation report
figures/                Baseline comparison figures
poster/                 Poster text, advanced figures, data, and compiled report
Snakefile               Reproducible workflow
run_all.sh              Fallback workflow without Snakemake
```

## Installation

Python 3.10 or newer is recommended.

```bash
git clone <your-repository-url>
cd OASIS-GitHub-Repository
python -m venv .venv
```

Activate the environment on macOS or Linux:

```bash
source .venv/bin/activate
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run the complete workflow

With Snakemake:

```bash
snakemake --cores 1
```

Without Snakemake:

```bash
bash run_all.sh
```

## Generate the advanced poster figures

```bash
PYTHONPATH=. python scripts/generate_advanced_figures.py
```

Windows PowerShell:

```powershell
$env:PYTHONPATH = "."
python scripts/generate_advanced_figures.py
```

The script writes ten high-resolution figures and supporting CSV files to `advanced_poster/`. The repository already includes the completed versions under `poster/`.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

The validation workflow checks:

- The RK4 implementation against an analytical exponential-decay solution
- Time-step convergence
- Finite and physically plausible temperatures
- The 85°C design limit
- Whole-system energy closure

## Configuration

Edit `config/oasis_config.json` to change:

- Rack count and rack heat load
- Computing-load and ambient-temperature profiles
- Thermal capacitances and conductances
- Local heat-capture fractions
- Cooling COP values
- Fan and pump auxiliary power
- Water-use assumptions
- Electricity, water, and grid-carbon factors

## Poster materials

- Full copy-ready content: `poster/POSTER_CONTENT.md`
- Advanced figures: `poster/figures/`
- Supporting plotted data: `poster/data/`
- Compiled figure and content report: `poster/report/OASIS_Poster_Content_and_Figures.pdf`

## Scope and limitations

This is a lumped-parameter engineering screening model. It is intended for comparative design analysis and reproducible documentation. It is not CFD, manufacturer certification, or physical prototype evidence. The results depend on editable assumptions and should be described as model estimates.
