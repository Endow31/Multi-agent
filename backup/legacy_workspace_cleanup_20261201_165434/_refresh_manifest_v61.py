import csv, hashlib, os

dest = "backup/v6.1_final_20261201_125853"
rows = []
for base, dirs, files in os.walk(dest):
    dirs.sort()
    for fn in sorted(files):
        if fn == "MANIFEST_SHA256.csv" or fn == "_qa_backup.log":
            continue
        p = os.path.join(base, fn)
        rel = os.path.relpath(p, dest).replace("\\", "/")
        rows.append((rel, hashlib.sha256(open(p, "rb").read()).hexdigest()))
with open(os.path.join(dest, "MANIFEST_SHA256.csv"), "w", encoding="utf-8", newline="") as fh:
    fh.write("path,sha256\n")
    for rel, h in rows:
        fh.write("%s,%s\n" % (rel, h))
print("rows", len(rows))
