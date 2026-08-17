---
name: save-chart
description: Make a chart from data and save it as an image file. Use when the user asks to plot, chart, graph, visualise, or show data, or wants to see a trend, comparison, distribution, or model result as a picture.
compatibility: opencode
---

## Scope

A script that produces one clear chart, saved to `output/charts/`, described in a sentence. This is usually the last checkpoint of a session, so it should look finished.

Add it to the script they already have rather than starting a new file, unless they ask otherwise. The point is that they leave with one thing they can re-run end to end.

## The pattern

```python
import matplotlib
matplotlib.use("Agg")          # no display in this environment
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path

Path("output/charts").mkdir(parents=True, exist_ok=True)

df = pd.read_csv("data/<file>.csv", usecols=["time", "<column>"])
df["time"] = pd.to_datetime(df["time"], errors="coerce")
df = df.dropna()

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(df["time"], df["<column>"], linewidth=0.8)
ax.set_xlabel("Time")
ax.set_ylabel("<column with units>")
ax.set_title("<what this shows, in plain words>")
ax.grid(alpha=0.3)
fig.autofmt_xdate()
fig.tight_layout()

out = "output/charts/<name>.png"
fig.savefig(out, dpi=150)
plt.close(fig)
print(f"saved {out}")
```

## Picking the chart

- **Something over time** → line plot. The default for sensor data.
- **Comparing groups** → bar chart.
- **One variable against another** → scatter, `alpha=0.3` when points overlap.
- **Predicted vs actual** → scatter with a diagonal reference line: `ax.plot([lo, hi], [lo, hi], "r--")`. Points hugging the line means the model works, and it reads instantly to a non-technical audience.
- **Spread of one variable** → histogram.

One chart per figure. Two panels only if they're genuinely being compared.

## Rules

- `matplotlib.use("Agg")` before importing pyplot, always — there's no display here and the script will hang or crash without it.
- **Save, never `plt.show()`.**
- Label both axes and include units. An unlabelled ocean chart is unreadable to everyone including the person who made it.
- Downsample before plotting more than ~50,000 points: `df.iloc[::10]`. The chart looks the same and renders faster.
- `plt.close(fig)` after saving, or figures accumulate in memory across a session.

## Reporting back

Give the script name and the image path, then one sentence on what the chart shows — the actual pattern, not a description of the axes. They can open the image; what they want from you is the reading of it.
