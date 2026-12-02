#!/usr/bin/env bash
set -euo pipefail

mkdir -p results figures validation
for model in air direct_chip hybrid; do
  python scripts/run_model.py \
    --config config/oasis_config.json \
    --model "$model" \
    --csv "results/${model}_timeseries.csv" \
    --summary "results/${model}_summary.json"
done

python scripts/compare_models.py \
  --summaries results/air_summary.json results/direct_chip_summary.json results/hybrid_summary.json \
  --csvs results/air_timeseries.csv results/direct_chip_timeseries.csv results/hybrid_timeseries.csv \
  --table results/model_comparison.csv \
  --markdown results/model_comparison.md \
  --figure figures/energy_water_comparison.png \
  --temperature-figure figures/temperature_comparison.png

python scripts/validate_models.py \
  --config config/oasis_config.json \
  --output validation/validation_report.json

python scripts/write_analysis.py \
  --summaries results/air_summary.json results/direct_chip_summary.json results/hybrid_summary.json \
  --validation validation/validation_report.json \
  --output results/sustainability_cost_analysis.md

python -m unittest discover -s tests -v
