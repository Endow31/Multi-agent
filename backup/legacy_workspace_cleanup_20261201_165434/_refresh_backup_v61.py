import hashlib, os, shutil, sys

dest = sys.argv[1]
root = os.path.abspath(".")
for rel in ("README.md", "report/TRO_report.md", "report/TRO_report.html",
            "report/TRO_report.docx", "report/_docx_input.md"):
    src = os.path.join(root, rel)
    dst = os.path.join(dest, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)

rows = []
for base, dirs, files in os.walk(dest):
    dirs.sort()
    for fn in sorted(files):
        if fn == "MANIFEST_SHA256.csv":
            continue
        path = os.path.join(base, fn)
        rel = os.path.relpath(path, dest).replace("\\", "/")
        rows.append((rel, hashlib.sha256(open(path, "rb").read()).hexdigest()))

with open(os.path.join(dest, "MANIFEST_SHA256.csv"), "w", encoding="utf-8", newline="") as fh:
    fh.write("path,sha256\n")
    for rel, h in rows:
        fh.write("%s,%s\n" % (rel, h))
print("refreshed", dest, "files", len(rows))
