import csv, hashlib, os, sys

dest = sys.argv[1]
bad = []
missing = []
n = 0
with open(os.path.join(dest, "MANIFEST_SHA256.csv"), encoding="utf-8") as fh:
    for row in csv.DictReader(fh):
        n += 1
        p = os.path.join(dest, row["path"].replace("/", os.sep))
        if not os.path.exists(p):
            missing.append(row["path"])
            continue
        if hashlib.sha256(open(p, "rb").read()).hexdigest() != row["sha256"]:
            bad.append(row["path"])

print("manifest rows", n, "missing", len(missing), "bad", len(bad))
if missing:
    print("missing examples", missing[:5])
if bad:
    print("bad examples", bad[:5])
raise SystemExit(1 if (missing or bad) else 0)
