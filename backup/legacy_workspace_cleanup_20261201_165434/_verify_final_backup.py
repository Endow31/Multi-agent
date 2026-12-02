# -*- coding: utf-8 -*-
from pathlib import Path
import csv, hashlib
D = Path("backup/v6.0_final_20261201_082059")
man = list(csv.DictReader((D/"MANIFEST_SHA256.csv").open(encoding="utf-8")))
listed = {r["path"] for r in man}
actual = set()
for p in D.rglob("*"):
    if p.is_file():
        rel = p.relative_to(D).as_posix()
        if rel != "MANIFEST_SHA256.csv":
            actual.add(rel)
extra = sorted(actual - listed)
missing = sorted(listed - actual)
print("listed", len(listed), "actual", len(actual))
print("extra", extra)
print("missing", missing)
bad = []
for r in man:
    p = D/r["path"]
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != r["sha256"]:
        bad.append(r["path"])
print("bad", bad)
