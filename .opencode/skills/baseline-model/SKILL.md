---
name: baseline-model
description: Train a small, honest predictive model on tabular data and report whether it actually works. Use when the user asks to predict, forecast, classify, or model a column, wants to try machine learning on their dataset, or asks whether something can be predicted from something else.
compatibility: opencode
---

## Scope

A working baseline **in one script they can run and keep**, in about twenty minutes, for someone who may not write code yet. Not a tuned model, not a deep network. If the baseline works, that's the result. If it doesn't, that's also a result and worth saying out loud.

Extend the script they already have from `dataset-recon` rather than starting a new file, unless they ask otherwise.

## Before you start

Profile the data first (`dataset-recon`) and confirm the target column is well populated. Modelling a target that's 6% filled produces a number that means nothing, and the user won't know to distrust it.

## The script

Write it to a file, run it, and keep what it prints to a dozen lines or so. Comment the lines a beginner wouldn't recognise — they will be reading this afterwards.

```python
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error

TARGET = "..."
FEATURES = [...]          # scalar numeric columns, chosen from the profile

df = pd.read_csv("data/<file>.csv", usecols=FEATURES + [TARGET])
df = df.dropna(subset=[TARGET])
df[FEATURES] = df[FEATURES].fillna(df[FEATURES].median())
print(f"{len(df):,} rows usable out of the full file")

X_train, X_test, y_train, y_test = train_test_split(
    df[FEATURES], df[TARGET], test_size=0.2, random_state=42
)

model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
model.fit(X_train, y_train)
pred = model.predict(X_test)

print(f"R2   {r2_score(y_test, pred):.3f}")
print(f"MAE  {mean_absolute_error(y_test, pred):.3f}")
print("\nMost useful columns:")
for name, score in sorted(zip(FEATURES, model.feature_importances_),
                          key=lambda p: -p[1])[:5]:
    print(f"  {name:<32} {score:.3f}")
```

Swap to `RandomForestClassifier` with `accuracy_score` if the target is a category.

## Rules that keep this honest

- **Always hold out a test set.** Scoring on training data produces a great number and a worthless model.
- **Watch for leakage.** If a feature is a restatement of the target — nitrate in mg/L predicting nitrate in µM — R² will be ~1.0 and the model has learned a unit conversion. Drop it and say why.
- **Report R² plainly.** Above ~0.7 is a real signal; near 0 means these columns don't predict this target. The second outcome is a legitimate finding, not a failure to hide.
- **Print metrics, not predictions.** Never dump the prediction array. Save to CSV if the user wants it.

## Reporting back

Give the filename, then say what was predicted from what, how well it worked in one sentence a non-specialist would understand, and which columns carried the signal. Feature importances are usually the most interesting part for a room like this — they say something about the ocean, not just about the model.
