import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import CHARTS_DIR, CHLOROPHYLL, find_data_file

PATH = find_data_file()
if PATH is None:
    raise SystemExit("No CSV found in data/. Drop a dataset file into data/ and re-run.")

df = pd.read_csv(PATH, skiprows=[1])  # row 1 is an ERDDAP units row (UTC, knots, m...)
print(f"Shape: {len(df):,} rows x {len(df.columns)} columns")

df["time"] = pd.to_datetime(df["time"])
print(f"Time range: {df['time'].min()}  ->  {df['time'].max()}  ({(df['time'].max() - df['time'].min())})")

print("\n--- How much is filled in (per column) ---")
filled = df.notna().sum()
print(pd.DataFrame({
    "non_null": filled,
    "pct_filled": (filled / len(df) * 100).round(1),
}))

print("\n--- Numeric summary ---")
num_cols = df.select_dtypes(include="number").columns
summary = df[num_cols].describe().T
summary["mode"] = df[num_cols].mode().iloc[0]
print(summary.round(4))

print("\n--- Text columns ---")
for col in df.select_dtypes(include=["object", "str"]).columns:
    vals = df[col]
    print(f"{col}: {vals.nunique():,} unique, mode = {vals.mode().iloc[0]!r}")

print("\n--- Spread & shape of numeric columns ---")
spread = pd.DataFrame({
    "variance": df[num_cols].var(),
    "std": df[num_cols].std(),
    "range": df[num_cols].max() - df[num_cols].min(),
    "skew": df[num_cols].skew(),
})
print(spread.round(4))

print("\n--- Surface chlorophyll by month ---")
MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
surface = df.loc[
    df["depth"].le(10),
    ["time", "depth", CHLOROPHYLL],
].dropna()

# Grouping by calendar month pools the readings from all available years.
monthly = (
    surface.assign(calendar_month=surface["time"].dt.month)
    .groupby("calendar_month")[CHLOROPHYLL]
    .agg(["count", "median"])
    .reindex(range(1, 13))
    .dropna(subset=["median"])
)

CHARTS_DIR.mkdir(parents=True, exist_ok=True)
fig, ax = plt.subplots(figsize=(10, 5.5))
bars = ax.bar(
    monthly.index,
    monthly["median"],
    color="#087f8c",
    width=0.72,
)
ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=8)
ax.set_xticks(range(1, 13))
ax.set_xticklabels([MONTH_NAMES[i - 1] for i in range(1, 13)], rotation=35, ha="right")
ax.set_xlabel("Calendar month")
ax.set_ylabel("Median chlorophyll estimate (dataset units)")
ax.set_title("Median Surface Chlorophyll by Calendar Month (depth 0-10 m, all years)")
ax.grid(axis="y", alpha=0.3)
ax.set_axisbelow(True)
fig.tight_layout()

out = CHARTS_DIR / "surface_chlorophyll_median_by_month.png"
fig.savefig(out, dpi=150)
plt.close(fig)

print(f"Rows used: {len(surface):,} across {len(monthly):,} calendar months")
print(monthly.round(4).to_string())
lowest = monthly["median"].idxmin()
highest = monthly["median"].idxmax()
print(f"Lowest calendar-month median: {MONTH_NAMES[lowest - 1]} ({monthly.loc[lowest, 'median']:.4f})")
print(f"Highest calendar-month median: {MONTH_NAMES[highest - 1]} ({monthly.loc[highest, 'median']:.4f})")
print(f"Saved chart: {out}")
