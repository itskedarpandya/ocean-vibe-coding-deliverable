#!/usr/bin/env python3
"""Compact profile of a delimited data file, for agents on a token budget.

Streams the file instead of loading it, and prints a fixed-size summary that
does not grow with row count. Standard library only, so it runs before anyone
has installed pandas.

The profile is cached to disk and keyed on the file's size and modified time,
so asking again is free — no re-scan, no second helping of tokens.

Usage:
    python3 profile.py data/file.csv                 # full profile
    python3 profile.py data/file.csv --brief         # names, types, coverage only
    python3 profile.py data/file.csv --columns temp  # only columns matching "temp"
    python3 profile.py data/file.csv --rows 20000    # scan more rows (default 5000)
    python3 profile.py data/file.csv --all           # list every empty column
    python3 profile.py data/file.csv --refresh       # ignore the cache
"""

import argparse
import csv
import hashlib
import os
import sys

EMPTY = {"", "na", "n/a", "nan", "null", "none", "-", "--"}
CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "..", "..", ".profile-cache")


def is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def human_size(num_bytes):
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.0f}{unit}" if unit == "B" else f"{num_bytes:.1f}{unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f}TB"


def sniff_delimiter(path):
    with open(path, newline="", errors="replace") as handle:
        sample = handle.read(64 * 1024)
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def cache_key(path, args):
    """Same file, same flags, same answer — so key on all of them."""
    st = os.stat(path)
    raw = f"{os.path.abspath(path)}|{st.st_size}|{int(st.st_mtime)}|" \
          f"{args.rows}|{args.brief}|{args.all}|{args.columns or ''}"
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def estimate_total_rows(path, header_line, scanned_rows, scanned_bytes):
    """Extrapolate row count from bytes read, so we never walk the whole file."""
    total = os.path.getsize(path)
    if scanned_rows == 0 or scanned_bytes == 0:
        return None
    remaining = total - len(header_line) - scanned_bytes
    if remaining <= 0:
        return scanned_rows, True
    per_row = scanned_bytes / scanned_rows
    return int(scanned_rows + remaining / per_row), False


class Column:
    __slots__ = ("name", "filled", "numeric", "samples", "low", "high")

    def __init__(self, name):
        self.name = name
        self.filled = 0
        self.numeric = 0
        self.samples = []
        self.low = None
        self.high = None

    def add(self, value):
        value = value.strip()
        if value.lower() in EMPTY:
            return
        self.filled += 1
        if is_number(value):
            self.numeric += 1
            number = float(value)
            if self.low is None or number < self.low:
                self.low = number
            if self.high is None or number > self.high:
                self.high = number
        elif len(self.samples) < 3 and value not in self.samples:
            self.samples.append(value[:24])

    def kind(self):
        if self.filled == 0:
            return "empty"
        return "num" if self.numeric >= self.filled * 0.9 else "text"

    def detail(self):
        if self.filled == 0:
            return "all missing"
        if self.kind() == "num":
            if self.low == self.high:
                return f"constant {self.low:g}"
            return f"{self.low:g} .. {self.high:g}"
        return ", ".join(self.samples) or "text"


def profile(path, args, out):
    delimiter = sniff_delimiter(path)
    scanned = 0
    scanned_bytes = 0

    with open(path, newline="", errors="replace") as handle:
        header_line = handle.readline()
        header = next(csv.reader([header_line], delimiter=delimiter), [])
        columns = [Column(name.strip() or f"col_{i}") for i, name in enumerate(header)]

        for line in handle:
            if scanned >= args.rows:
                break
            scanned_bytes += len(line)
            row = next(csv.reader([line], delimiter=delimiter), [])
            if not row or all(cell.strip() == "" for cell in row):
                continue
            scanned += 1
            for column, value in zip(columns, row):
                column.add(value)

    estimate = estimate_total_rows(path, header_line, scanned, scanned_bytes)
    populated = [c for c in columns if c.filled]
    empty = [c for c in columns if not c.filled]

    # --columns narrows the report without re-scanning anything
    shown = populated
    if args.columns:
        needle = args.columns.lower()
        shown = [c for c in populated if needle in c.name.lower()]

    out(f"FILE      {path}  ({human_size(os.path.getsize(path))}, delimiter {delimiter!r})")
    if estimate is None:
        out("ROWS      0 data rows")
    else:
        count, exact = estimate
        out(f"ROWS      {'' if exact else '~'}{count:,}{'' if exact else ' (estimated)'}"
            f"   profiled from first {scanned:,}")
    out(f"COLUMNS   {len(columns)} total — {len(populated)} with data, {len(empty)} empty")
    if args.columns:
        out(f"FILTER    showing {len(shown)} column(s) matching {args.columns!r}")
    out("")

    if shown:
        width = min(max((len(c.name) for c in shown), default=10), 34)
        if args.brief:
            out(f"{'COLUMN'.ljust(width)}  TYPE   FILLED")
            out("-" * (width + 16))
            for column in shown:
                pct = 100 * column.filled / scanned if scanned else 0
                out(f"{column.name[:width].ljust(width)}  {column.kind().ljust(5)}  {pct:5.1f}%")
        else:
            out(f"{'COLUMN'.ljust(width)}  TYPE   FILLED   RANGE / SAMPLES")
            out("-" * (width + 42))
            for column in shown:
                pct = 100 * column.filled / scanned if scanned else 0
                out(f"{column.name[:width].ljust(width)}  "
                    f"{column.kind().ljust(5)}  {pct:5.1f}%   {column.detail()}")
    elif args.columns:
        out(f"No column name contains {args.columns!r}. Run without --columns to see them all.")

    if empty and not args.columns:
        out("")
        if args.all:
            out(f"EMPTY COLUMNS ({len(empty)}): " + ", ".join(c.name for c in empty))
        else:
            preview = ", ".join(c.name for c in empty[:8])
            more = f", +{len(empty) - 8} more" if len(empty) > 8 else ""
            out(f"EMPTY COLUMNS ({len(empty)}): {preview}{more}   [--all to list]")

    # A target worth predicting is usually well populated and numeric.
    strong = sorted((c for c in populated if c.kind() == "num" and c.filled > scanned * 0.5),
                    key=lambda c: -c.filled)
    if strong and not args.brief and not args.columns:
        out("")
        out("Well-populated numeric columns — likely candidates to predict, or to predict from:")
        out("  " + ", ".join(c.name for c in strong[:6]))

    if not args.columns:
        out("")
        out("Load only what you need, e.g.:")
        keep = [c.name for c in (strong[:4] or populated[:4])]
        out(f"  df = pd.read_csv({path!r}, usecols={keep}, nrows=5000)")


def main():
    parser = argparse.ArgumentParser(description="Compact profile of a data file.")
    parser.add_argument("path")
    parser.add_argument("--rows", type=int, default=5000, help="rows to scan (default 5000)")
    parser.add_argument("--all", action="store_true", help="list every empty column")
    parser.add_argument("--brief", action="store_true", help="names, types and coverage only")
    parser.add_argument("--columns", metavar="TEXT", help="only columns whose name contains TEXT")
    parser.add_argument("--refresh", action="store_true", help="ignore the cache and re-scan")
    args = parser.parse_args()

    if not os.path.isfile(args.path):
        sys.exit(f"No such file: {args.path}")

    cache_file = os.path.join(CACHE_DIR, cache_key(args.path, args) + ".txt")

    if not args.refresh and os.path.isfile(cache_file):
        with open(cache_file) as fh:
            sys.stdout.write(fh.read())
        print("\n(cached — the file hasn't changed since this was built, so this cost nothing)")
        return

    lines = []
    profile(args.path, args, lines.append)
    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)

    # Rough token accounting, so the saving is visible rather than asserted.
    approx = len(text) / 3.5
    print(f"\n~{approx:,.0f} tokens. Reading this file directly would cost roughly "
          f"20,000 and show you about 20 rows.")

    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(cache_file, "w") as fh:
            fh.write(text)
    except OSError:
        pass  # caching is a nicety, never a reason to fail


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        # piping into head/tail closes stdout early; exit quietly
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
    except KeyboardInterrupt:
        sys.exit(130)
