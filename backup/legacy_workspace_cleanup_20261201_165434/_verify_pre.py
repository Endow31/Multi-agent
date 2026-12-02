import csv, hashlib
from pathlib import Path
D = Path("backup/v6_pre_20261201_054201")
man = list(csv.DictReader((D/"MANIFEST_SHA256.csv").open(encoding="utf-8")))
missing = bad = 0
for r in man:
    p = D/r["path"]
    if not p.is_file():
        missing += 1
    elif hashlib.sha256(p.read_bytes()).hexdigest() != r["sha256"]:
        bad += 1
print("pre-backup rows", len(man), "missing", missing, "bad", bad)
