"""Shared paths and constants for the pipeline scripts.

Every script in this project looks up its inputs here, so renaming the dataset
or moving folders only ever touches one file.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
CHARTS_DIR = OUTPUT_DIR / "charts"

PREPROCESSED_FILE = OUTPUT_DIR / "preprocessed.csv"

# The column the models are trained to predict.
TARGET = "estimate_of_chlorophyll_in_seawater_from_fluorescence"
# Readable alias used by the exploration scripts.
CHLOROPHYLL = TARGET


def find_data_file():
    """Return the first dataset CSV in data/, or None if there isn't one."""
    csvs = sorted(DATA_DIR.glob("*.csv"))
    return csvs[0] if csvs else None