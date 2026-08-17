# Project context

Vibe-coding event workspace. Everything for the current task is in this folder.

## Write scripts — don't do the analysis yourself

**The deliverable is a script they can run, read and keep**, not an answer typed into the chat.

- Save as plain names here: `explore.py`, `model.py`, `chart.py`.
- Build one script up across the session; don't start a fresh file each time.
- Run it after writing it, and fix what breaks before handing it back.
- Report the filename plus a sentence or two on what it printed.

## Data files

Participant data is in `data/`. When asked about "the data", look there.

You need a file's **structure** to write code against it, not its contents.

- **Never use the read tool on `.csv`, `.nc`, `.parquet` or `.json`.** Run
  `python3 .opencode/skills/dataset-recon/profile.py <path>` — it gives you column
  names, types and coverage for a fraction of the cost, and caches the result.
- Following up on specific columns? `--columns temp`. Just need names and types? `--brief`.
  Don't reprint a full profile you already have.
- Scripts print summaries, never data: `df.shape`, `df.info()`, `df.describe()`, `df.head(5)`.
  Never a bare `df`.
- Load narrowly: `pd.read_csv(path, usecols=[...], nrows=5000)`. Drop `nrows` once it runs clean.

## Keep output small

Anything printed is carried for the rest of the session and re-charged every turn.

- Charts and tables save to `output/`, not stdout. Give the path.
- Cap noisy commands at the source: `pip install -q`, `... 2>&1 | tail -20`.
- On failure, read the end of the traceback — don't re-run the whole thing.
- Don't re-read a file you just wrote.

## Keep replies short

- Lead with the answer. No preamble, no restating the request, no "Great question".
- Two or three sentences plus a filename is a complete report.
- **Never paste a script into the chat.** They can open the file; pasting pays for it twice.

## Style

Short readable scripts over frameworks. Standard library plus pandas, numpy, matplotlib,
scikit-learn. Comment the non-obvious lines — they're learning to read this code.
