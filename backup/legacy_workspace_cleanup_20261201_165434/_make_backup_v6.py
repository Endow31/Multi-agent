# -*- coding: utf-8 -*-
"""Create the final v6.0 backup with a SHA256 manifest, then verify it."""
import hashlib
import os
import shutil
from pathlib import Path

ROOT = Path.cwd().resolve()
DST = ROOT / "backup" / "v6.0_final_20261201_082059"
if DST.exists():
    raise SystemExit("destination already exists: " + str(DST))

INCLUDE = ["README.md", "sim", "tools", "figures", "report"]
SKIP_DIR_NAMES = {"__pycache__"}
SKIP_SUFFIXES = {".pyc", ".pyo"}


def iter_files(src: Path):
    if src.is_file():
        yield src
        return
    for dirpath, dirnames, filenames in os.walk(src):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIR_NAMES)
        for name in sorted(filenames):
            if Path(name).suffix in SKIP_SUFFIXES:
                continue
            yield Path(dirpath) / name


count = 0
for rel in INCLUDE:
    src = ROOT / rel
    if not src.exists():
        raise SystemExit("missing source: " + str(src))
    for f in iter_files(src):
        r = f.relative_to(ROOT)
        out = DST / r
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out)
        count += 1
print("copied", count, "files to", DST)

rows = []
for f in iter_files(DST):
    rel = f.relative_to(DST).as_posix()
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    rows.append((rel, f.stat().st_size, h))
rows.sort(key=lambda x: x[0])
manifest = DST / "MANIFEST_SHA256.csv"
with manifest.open("w", encoding="utf-8", newline="\n") as fh:
    fh.write("path,bytes,sha256\n")
    for rel, size, h in rows:
        fh.write("%s,%d,%s\n" % (rel, size, h))
print("manifest rows", len(rows))

missing = 0
bad = 0
for rel, size, h in rows:
    p = DST / rel
    if not p.is_file():
        missing += 1
        continue
    if hashlib.sha256(p.read_bytes()).hexdigest() != h:
        bad += 1
print("VERIFY missing", missing, "bad", bad, "files", len(rows))
if missing or bad:
    raise SystemExit(1)
