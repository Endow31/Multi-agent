import csv, hashlib, os

dest = "backup/v6.1_final_20261201_125853"
bad, missing, n = [], [], 0
with open(os.path.join(dest, "MANIFEST_SHA256.csv"), encoding="utf-8") as fh:
    for row in csv.DictReader(fh):
        n += 1
        p = os.path.join(dest, row["path"])
        if not os.path.exists(p):
            missing.append(row["path"])
        elif hashlib.sha256(open(p, "rb").read()).hexdigest() != row["sha256"]:
            bad.append(row["path"])
print("rows", n, "missing", len(missing), "bad", len(bad))
