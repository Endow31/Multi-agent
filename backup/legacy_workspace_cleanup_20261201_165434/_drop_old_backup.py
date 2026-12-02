# -*- coding: utf-8 -*-
"""Remove the superseded same-version backup directory (exact literal path, verified)."""
from pathlib import Path
import shutil, csv, hashlib

root = Path.cwd().resolve()
target = (root / "backup" / "v6.0_final_20261201_082059").resolve()
if root not in target.parents:
    raise SystemExit("outside workspace: " + str(target))
if target.exists():
    man = target / "MANIFEST_SHA256.csv"
    if not man.is_file():
        raise SystemExit("refusing to delete without manifest: " + str(target))
    rows = list(csv.DictReader(man.open(encoding="utf-8")))
    bad = sum(1 for r in rows if not (target / r["path"]).is_file())
    print("deleting", target, "manifest rows", len(rows), "missing", bad)
    shutil.rmtree(target)
print("exists now", target.exists())
