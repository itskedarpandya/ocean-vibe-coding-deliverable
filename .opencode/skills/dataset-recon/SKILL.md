---
name: dataset-recon
description: Figure out what is inside a dataset file (CSV, NetCDF, Parquet, JSON) without reading it into the conversation. Use whenever the user asks what is in the data, what the columns mean, whether a column is usable, or asks to explore, inspect, summarise, or get started with a dataset — and before writing any code that loads it.
compatibility: opencode
---

## Why this exists

You are going to write a script that loads this file. To do that you need its **structure** — column names, types, how much of each column is actually populated. You do not need to read its contents.

Data files here run to tens of MB with hundreds of columns. The read tool caps out at 50KB, so calling it on a CSV costs about 20,000 tokens and returns roughly 20 rows — enough to burn a large slice of the session budget and still not tell you whether a column is usable.

Profile the file instead. Everything you need to write correct code, at a fraction of the cost.

## Step 1 — profile it

```bash
python3 .opencode/skills/dataset-recon/profile.py data/<file>.csv
```

Prints file size, estimated row count, and one line per column: type, percent filled, and either a numeric range or sample values. Standard library only, so it works before anything is installed.

Results are cached against the file's size and modified time, so running it again costs nothing and returns instantly. Use `--refresh` only if you changed the file outside this session.

| Flag | Use it when |
|---|---|
| `--columns TEXT` | Following up on particular columns. Costs a fraction of a full profile — prefer this over reprinting everything. |
| `--brief` | You only need names, types and coverage. About a third shorter. |
| `--rows N` | The first 5000 rows aren't representative — sparse instruments, sorted files. |
| `--all` | You need the full list of empty columns rather than the first eight. |

For NetCDF (`.nc`), use `ncdump -h <file>` if available, otherwise `python3 -c "import xarray; print(xarray.open_dataset('<file>'))"`.

## Step 2 — read the profile properly

Three things decide whether this dataset is workable, and all three are in the output:

- **Percent filled.** Instrument data is often sparse. A column at 6% coverage is not a feature — it's a handful of readings scattered across the file. Anything you plan to model on should be well populated, and so should your target.
- **Empty and constant columns.** Drop them. "constant" in the range field means every value is identical, which carries no signal.
- **Columns holding packed lists.** A cell containing `401.4,405.3,409.3,...` is a spectrum stuffed into one field, not a number. It needs parsing before it's usable, which is usually more than a 42-minute session has room for. Prefer the scalar columns.

## Step 3 — write the loading script

The output of this skill is a script, not a chat message. Something like `explore.py`, which they run and keep:

```python
import pandas as pd

PATH = "data/<file>.csv"
COLS = ["time", "SATCTD7229_T", "SATFL30338_CDOM"]   # chosen from the profile

df = pd.read_csv(PATH, usecols=COLS, nrows=5000)     # drop nrows once it runs clean
print(f"{len(df):,} rows, {len(df.columns)} columns")
print(df.describe())
```

Never `pd.read_csv(path)` on its own — always pass `usecols`. Keep `nrows` on until the script runs clean, then remove it.

Run the script. If it throws, fix it before handing it over.

## Reporting back

Give them the filename and, in plain language: how big the file is, which columns are usable, which are empty or sparse, and two or three concrete things they could build next. Don't paste the column list or the script into the chat — both are in files they can open.
