"""The files a step reads by the thousand (raw records, correlations of other programs), listed with their size and
modification time in its data/input_files.csv, so that a later step sees when they were changed under its results.

A file counts as changed when its size or its modification time is another, as for rsync (its quick check) and git (the
index); make and Snakemake go by the time alone.  The contents are not read: that would take as long as the step itself.
Only files the step used count.  Files that were added or are gone since do not make the results wrong, only perhaps
incomplete: they are reported and the results are used (raw records are often moved to an archive after swant clean).
"""

import csv
import os

NAME = (
    "input_files.csv"  # file, size (bytes), mtime (ns), used (1: read into the results, 0: only found below the folder)
)


def find_files(folder):
    """Every file below folder (absolute paths), without those whose name or folder starts with a dot, in alphabetical
    order."""
    out = []
    for root, dirs, files in os.walk(os.path.abspath(folder), followlinks=True):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        out += [os.path.join(root, f) for f in sorted(files) if not f.startswith(".")]
    return out


def signature(path):
    st = os.stat(path)
    return st.st_size, st.st_mtime_ns


def write(path, files, used):
    """files: {file: signature}, used: those read into the results."""
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "size", "mtime", "used"])
        w.writerows([f, *sizes, int(f in used)] for f, sizes in files.items())


def compare(path, folders):
    """The list at path against the files now below folders -> (used files that changed, number added, number of used
    files gone); nothing without a list (results of an older SWANT) or when none of the folders is there."""
    if not os.path.exists(path) or not any(map(os.path.isdir, folders)):
        return [], 0, 0
    now = {f for folder in folders for f in find_files(folder)}
    with open(path, newline="") as fh:
        rows = {r["file"]: r for r in csv.DictReader(fh)}
    used = [f for f, r in rows.items() if r["used"] == "1"]
    changed = [f for f in used if f in now and signature(f) != (int(rows[f]["size"]), int(rows[f]["mtime"]))]
    return changed, len(now - rows.keys()), len(set(used) - now)
