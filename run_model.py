#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from oasis.models import load_config, simulate_model, write_csv, write_json


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--model", choices=["air", "direct_chip", "hybrid"], required=True)
    parser.add_argument("--csv", required=True)
    parser.add_argument("--summary", required=True)
    args = parser.parse_args()
    rows, summary = simulate_model(load_config(args.config), args.model)
    write_csv(rows, args.csv)
    write_json(summary, args.summary)
    print(f"Completed {summary['display_name']}: PUE={summary['pue']:.3f}, peak IT={summary['peak_it_temperature_c']:.2f} C")


if __name__ == "__main__":
    main()
