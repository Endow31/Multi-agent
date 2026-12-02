# -*- coding: utf-8 -*-
"""Verify the final v6.0 backup: manifest completeness, hash, and in-backup QA."""
import csv, hashlib, os, subprocess, sys
from pathlib import Path

ROOT = Path.cwd().resolve()
D = ROOT / "backup" / "v6.0_final_20261201_082328"
rows = list(csv.DictReader((D / "MANIFEST_SHA256.csv").open(encoding="utf-8")))
listed = {r["path"]: (int(r["bytes"]), r["sha256"]) for r in rows}
actual = set()
for p in D.rglob("*"):
    if p.is_file():
        rel = p.relative_to(D).as_posix()
        if rel != "MANIFEST_SHA256.csv":
            actual.add(rel)
missing = sorted(set(listed) - actual)
extra = sorted(actual - set(listed))
bad = []
sizes = []
for rel, (size, h) in listed.items():
    p = D / rel
    if not p.is_file():
        continue
    if p.stat().st_size != size:
        sizes.append(rel)
    if hashlib.sha256(p.read_bytes()).hexdigest() != h:
        bad.append(rel)
print("manifest entries", len(listed))
print("files on disk", len(actual))
print("missing", len(missing), missing[:3])
print("extra", len(extra), extra[:3])
print("size mismatches", len(sizes), sizes[:3])
print("hash mismatches", len(bad), bad[:3])

env = dict(os.environ)
env["PYTHONIOENCODING"] = "utf-8"
r = subprocess.run([sys.executable, "-X", "utf8", "sim/qa_report.py"],
                   cwd=str(D), env=env, capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
tail = [ln for ln in r.stdout.splitlines() if ln.strip()][-6:]
print("QA exit", r.returncode)
print("\n".join(tail))
if missing or extra or sizes or bad or r.returncode != 0:
    raise SystemExit(1)
print("BACKUP VERIFIED")
