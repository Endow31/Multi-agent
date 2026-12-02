import hashlib, os, shutil
from datetime import datetime

ROOT = os.path.abspath(".")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
DEST = os.path.join(ROOT, "backup", "v6.1_final_" + STAMP)
os.makedirs(DEST)

for name in ("README.md", "sim", "tools", "figures", "report"):
    src = os.path.join(ROOT, name)
    dst = os.path.join(DEST, name)
    if os.path.isdir(src):
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)

rows = []
for base, dirs, files in os.walk(DEST):
    dirs.sort()
    for fn in sorted(files):
        if fn == "MANIFEST_SHA256.csv":
            continue
        path = os.path.join(base, fn)
        rel = os.path.relpath(path, DEST).replace("\\", "/")
        h = hashlib.sha256(open(path, "rb").read()).hexdigest()
        rows.append((rel, h))

with open(os.path.join(DEST, "MANIFEST_SHA256.csv"), "w", encoding="utf-8", newline="") as fh:
    fh.write("path,sha256\n")
    for rel, h in rows:
        fh.write("%s,%s\n" % (rel, h))

print(DEST)
print("files", len(rows))
