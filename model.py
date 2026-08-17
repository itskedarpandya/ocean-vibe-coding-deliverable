import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split

from config import CHARTS_DIR, PREPROCESSED_FILE, TARGET

FEATURES = [
    "cdom",
    "backscattering_red",
    "sea_water_temperature",
    "sea_water_practical_salinity",
    "sea_water_density",
    "depth",
]

df = pd.read_csv(PREPROCESSED_FILE, usecols=FEATURES + [TARGET, "year"])
df = df.dropna(subset=[TARGET])
print(f"{len(df):,} rows usable for modelling")
print(f"Rows per year: {df['year'].value_counts().sort_index().to_dict()}")

# --- Honest split: train on 2023-2025, test on unseen 2026 (casts never seen before) ---
train = df[df["year"] <= 2025]
test = df[df["year"] == 2026]
X_train, y_train = train[FEATURES], train[TARGET]
X_test, y_test = test[FEATURES], test[TARGET]
print(f"temporal split -> train: {len(X_train):,} (2023-2025)   test: {len(X_test):,} (2026)")

def feature_importance(model, features):
    """Rank the model's inputs by how much they helped the prediction.

    RandomForest reports 'feature importances' — the share of the tree splits
    that relied on each column, summed to 1. Higher = the model leans on it more.
    """
    importance = pd.Series(model.feature_importances_, index=features).sort_values(ascending=False)
    print("\nMost useful columns (temporal split):")
    for name, score in importance.items():
        print(f"  {name:<32} {score:.3f}")
    return importance


def plot_predicted_vs_actual(actual, predicted):
    """Save a scatter plot comparing predictions with held-out observations."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    lo = min(actual.min(), predicted.min())
    hi = max(actual.max(), predicted.max())

    fig, ax = plt.subplots(figsize=(7, 7))
    ax.scatter(actual, predicted, alpha=0.25, s=14, color="#087f8c", edgecolors="none")
    ax.plot([lo, hi], [lo, hi], "--", color="#d1495b", linewidth=2, label="perfect prediction")
    ax.set_xlabel("Actual chlorophyll (dataset units)")
    ax.set_ylabel("Predicted chlorophyll (dataset units)")
    ax.set_title("Predicted vs Actual Chlorophyll (2026 held-out data)")
    ax.set_aspect("equal", adjustable="box")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()

    out = CHARTS_DIR / "chlorophyll_predicted_vs_actual_2026.png"
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"Saved prediction chart: {out}")
    return out


model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
model.fit(X_train, y_train)
pred = model.predict(X_test)

importance = feature_importance(model, FEATURES)

r2 = r2_score(y_test, pred)
mae = mean_absolute_error(y_test, pred)
rmse = root_mean_squared_error(y_test, pred)
print("\n--- Evaluation: trained 2023-2025, tested on 2026 (never seen) ---")
print(f"R2    {r2:.3f}")
print(f"MAE   {mae:.3f}")
print(f"RMSE  {rmse:.3f}")
print(f"mean  {y_test.mean():.3f}")
plot_predicted_vs_actual(y_test, pred)

# --- Reference: the old (leaky) random split, same model and params ---
Xr_train, Xr_test, yr_train, yr_test = train_test_split(
    df[FEATURES], df[TARGET], test_size=0.25, random_state=42
)
model.fit(Xr_train, yr_train)
r_pred = model.predict(Xr_test)
r2_r = r2_score(yr_test, r_pred)
mae_r = mean_absolute_error(yr_test, r_pred)
rmse_r = root_mean_squared_error(yr_test, r_pred)
print("\n--- Reference: random 75/25 split (previous, leaky) ---")
print(f"R2    {r2_r:.3f}")
print(f"MAE   {mae_r:.3f}")
print(f"RMSE  {rmse_r:.3f}")

print("\n--- Comparison ---")
print(f"{'metric':<6} {'random split':>12} {'temporal split':>14}")
print(f"{'R2':<6} {r2_r:>12.3f} {r2:>14.3f}")
print(f"{'MAE':<6} {mae_r:>12.3f} {mae:>14.3f}")
print(f"{'RMSE':<6} {rmse_r:>12.3f} {rmse:>14.3f}")

# --- Variants: same honest temporal split, different feature sets ---
def train_and_evaluate(df, features, label):
    """Train a fresh RandomForest on 2023-2025 and score it on 2026."""
    train = df[df["year"] <= 2025]
    test = df[df["year"] == 2026]
    model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(train[features], train[label])
    pred = model.predict(test[features])
    return {
        "R2": r2_score(test[label], pred),
        "MAE": mean_absolute_error(test[label], pred),
        "RMSE": root_mean_squared_error(test[label], pred),
    }


full = pd.read_csv(PREPROCESSED_FILE)
full = full.dropna(subset=[TARGET])
ALL_19 = [c for c in full.columns if c != TARGET]

GROUPS = {
    "optics (cdom, backscattering_red)": ["cdom", "backscattering_red"],
    "physics (T, S, density, depth)": [
        "sea_water_temperature", "sea_water_practical_salinity",
        "sea_water_density", "depth",
    ],
    "all 19 features": ALL_19,
}

print("\n--- Variants: trained 2023-2025, tested on 2026 (same honest split) ---")
variant_metrics = {"honest 6 features": {"R2": r2, "MAE": mae, "RMSE": rmse}}
for name, feats in GROUPS.items():
    variant_metrics[name] = train_and_evaluate(full, feats, TARGET)

print(f"{'model':<34} {'R2':>8} {'MAE':>8} {'RMSE':>8}")
for name, m in variant_metrics.items():
    print(f"{name:<34} {m['R2']:>8.3f} {m['MAE']:>8.3f} {m['RMSE']:>8.3f}")
