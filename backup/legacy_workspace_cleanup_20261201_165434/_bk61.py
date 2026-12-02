# -*- coding: utf-8 -*-
"""Back up current v6.0 with SHA256 manifest and verify."""
import hashlib, os, shutil
from pathlib import Path

ROOT = Path.cwd().resolve()
NAME = "v6.0_pre_v61_20261201_101251"
DST = ROOT / "backup" / NAME
if DST.exists():
    raise SystemExit("exists: " + str(DST))

INCLUDE = ["README.md", "sim", "tools", "figures", "report"]
SKIP_DIRS = {"__pycache__"}
SKIP_SUFFIX = {".pyc", ".pyo"}


def iter_files(src):
    if src.is_file():
        yield src
        return
    for dp, dns, fns in os.walk(src):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS)
        for n in sorted(fns):
            if Path(n).suffix in SKIP_SUFFIX:
                continue
            yield Path(dp) / n


n = 0
for rel in INCLUDE:
    src = ROOT / rel
    if not src.exists():
        raise SystemExit("missing: " + str(src))
    for f in iter_files(src):
        out = DST / f.relative_to(ROOT)
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out)
        n += 1
print("copied", n)

rows = []
for f in iter_files(DST):
    rel = f.relative_to(DST).as_posix()
    rows.append((rel, f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()))
rows.sort()
with (DST / "MANIFEST_SHA256.csv").open("w", encoding="utf-8", newline="\n") as fh:
    fh.write("path,bytes,sha256\n")
    for rel, size, h in rows:
        fh.write("%s,%d,%s\n" % (rel, size, h))
print("rows", len(rows))

missing = bad = 0
for rel, size, h in rows:
    p = DST / rel
    if not p.is_file():
        missing += 1
    elif p.stat().st_size != size or hashlib.sha256(p.read_bytes()).hexdigest() != h:
        bad += 1
print("VERIFY missing", missing, "bad", bad)
print("BACKUP", DST)
if missing or bad:
    raise SystemExit(1)
