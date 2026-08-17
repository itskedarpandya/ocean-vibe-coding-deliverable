"""Run the whole analysis pipeline end to end.

   python3 main.py

Stages, in order:
   1. explore.py      — dataset overview, coverage report, monthly chlorophyll chart
   2. preprocess.py   — dedupe, type-check, drop/fill nulls, feature engineering
   3. model.py        — train the honest model + variants, evaluate, save charts

Everything each stage writes lands in output/ (charts in output/charts/).
"""

import subprocess
import sys

from config import find_data_file

STEPS = [
    ("explore.py", "Exploring the dataset"),
    ("preprocess.py", "Preprocessing the data"),
    ("model.py", "Training and evaluating the model"),
]


def main():
    data = find_data_file()
    if data is None:
        sys.exit("No CSV found in data/. Drop a dataset file into data/ and re-run.")
    print(f"Using dataset: {data}")

    for script, description in STEPS:
        print(f"\n{'=' * 64}\n[{script}] {description}\n{'=' * 64}")
        result = subprocess.run([sys.executable, script])
        if result.returncode != 0:
            sys.exit(f"Pipeline stopped: {script} failed (exit {result.returncode})")

    print("\nPipeline complete. Charts and tables are in output/.")


if __name__ == "__main__":
    main()
