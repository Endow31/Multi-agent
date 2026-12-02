"""校验 reference/catalog.json 与磁盘 PDF 的一致性。

用法：python sim/check_reference.py
预期输出：55 条记录 / 44 篇唯一全文 / 11 条仅元数据
"""
import json, os, glob, hashlib, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "reference")
cat = json.load(open(os.path.join(REF, "catalog.json"), encoding="utf-8"))
pdfs = {os.path.basename(p): p for p in glob.glob(os.path.join(REF, "*.pdf"))}

bad = []
for c in cat:
    p = c.get("pdf")
    exists = bool(p) and p in pdfs
    if bool(c.get("fulltext")) != exists:
        bad.append((c["key"], c.get("fulltext"), exists))
    if exists and c["pdf"] not in pdfs:
        bad.append((c["key"], "missing pdf", c["pdf"]))

h = {}
for n, p in pdfs.items():
    h.setdefault(hashlib.sha256(open(p, "rb").read()).hexdigest(), []).append(n)
dups = [v for v in h.values() if len(v) > 1]

print("records:", len(cat))
print("unique fulltext PDFs:", len(h))
print("metadata only:", sum(1 for c in cat if not c.get("fulltext")))
if dups:
    print("DUPLICATE PDFs:", dups)
if bad:
    print("INCONSISTENT:", bad)
if not dups and not bad:
    print("OK: catalog, fulltext flags and PDFs are consistent")
sys.exit(1 if (dups or bad) else 0)
