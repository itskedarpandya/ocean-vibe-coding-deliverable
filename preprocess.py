import pandas as pd

from config import CHLOROPHYLL, PREPROCESSED_FILE, find_data_file

PATH = find_data_file()
if PATH is None:
    raise SystemExit("No CSV found in data/. Drop a dataset file into data/ and re-run.")
OUT = PREPROCESSED_FILE

df = pd.read_csv(PATH, skiprows=[1])  # row 1 is the ERDDAP units row (UTC, knots, m...)
print(f"1. Loaded: {len(df):,} rows x {len(df.columns)} columns")

# --- 2. Remove duplicate rows (identical time/depth/sensor snapshot) ---
before = len(df)
df = df.drop_duplicates()
print(f"2. Duplicates removed: {before - len(df):,}  ->  {len(df):,} rows")

# --- 3. Data type inconsistencies: text hiding in numeric columns ---
NUMERIC_FEATURES = [
    "wind_speed", "air_temperature", "cloud_cover", "estimated_wave_height",
    "sea_surface_temperature", "sea_surface_salinity",
    "sea_water_temperature", "sea_water_practical_salinity", "sea_water_absolute_salinity",
    "sea_water_conservative_temperature", "sea_water_density", "sea_water_pressure",
    "cdom", CHLOROPHYLL, "backscattering_red", "backscattering_blue", "depth",
]
print("3. Type-inconsistency check (text found inside numeric columns):")
n_bad = 0
for col in NUMERIC_FEATURES:
    coerced = pd.to_numeric(df[col], errors="coerce")
    bad = df[col].notna() & coerced.isna()
    if bad.any():
        n_bad += 1
        print(f"   {col}: {int(bad.sum()):,} non-numeric values, e.g. {df.loc[bad, col].unique()[:5]}")
    df[col] = coerced
if n_bad == 0:
    print("   No textual values found in any numeric column (already clean).")

# --- 4. Remove nulls: keep only rows with a chlorophyll reading (training target) ---
before = len(df)
df = df[df[CHLOROPHYLL].notna()]
print(f"4. Rows dropped (no chlorophyll reading): {before - len(df):,}  ->  {len(df):,} rows")

# --- 5. Drop constant / near-useless columns ---
DROP_CONSTANT = ["station_id", "latitude", "longitude"]  # one mooring site, fixed coords
df = df.drop(columns=[c for c in DROP_CONSTANT if c in df.columns])
print(f"5. Dropped constant columns: {DROP_CONSTANT}")

# --- 6. Feature engineering ---
t = pd.to_datetime(df["time"])
df["month"] = t.dt.month            # strong seasonal signal (see monthly chart)
df["day_of_year"] = t.dt.dayofyear  # continuous seasonality for the model
df["hour"] = t.dt.hour              # diurnal cycle in surface waters
df["year"] = t.dt.year              # keep the year for an honest temporal train/test split
df = df.drop(columns=["time"])

# wind_direction: 16-point compass text -> compass angle in degrees (N=0, NE=45, ...)
COMPASS = {"N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5, "E": 90, "ESE": 112.5,
           "SE": 135, "SSE": 157.5, "S": 180, "SSW": 202.5, "SW": 225, "WSW": 247.5,
           "W": 270, "WNW": 292.5, "NW": 315, "NNW": 337.5}
df["wind_direction_deg"] = df["wind_direction"].map(COMPASS)
df = df.drop(columns=["wind_direction"])
print("6. Engineered features: month, day_of_year, hour, year, wind_direction_deg")

# --- 7. Handle remaining nulls in features: median-fill (sensor gaps are small) ---
# Too-sparse features carry little signal and get dropped instead of being invented.
DROP_SPARSE = [c for c in ["secchi_depth", "backscattering_blue"] if c in df.columns]
df = df.drop(columns=DROP_SPARSE)
fill_counts = {}
for col in df.columns:
    if col == CHLOROPHYLL or df[col].dtype not in ["float64", "int64"]:
        continue
    n_null = int(df[col].isna().sum())
    if n_null:
        fill_counts[col] = n_null
        df[col] = df[col].fillna(df[col].median())
print(f"7. Dropped sparse features: {DROP_SPARSE}")
if fill_counts:
    for col, n in fill_counts.items():
        print(f"   median-filled {col}: {n:,} values")
else:
    print("   no feature nulls to fill")

# --- 8. Save and report ---
df.to_csv(OUT, index=False)
print(f"\n8. Final dataset: {len(df):,} rows x {len(df.columns)} columns -> saved to {OUT}")
print(f"   Columns: {list(df.columns)}")
print("\n--- Snapshot (first 5 rows, rounded) ---")
print(df.head(5).round(4).to_string())
print("\n--- dtypes ---")
print(df.dtypes.to_string())
