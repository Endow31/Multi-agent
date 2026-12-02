# -*- coding: utf-8 -*-
"""Verify reference/catalog.json against the PDFs on disk.

Run from the repository root:  python -X utf8 tools/verify_reference.py
"""
import glob, hashlib, io, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "reference")
catalog = json.load(io.open(os.path.join(REF, "catalog.json"), encoding="utf-8"))
pdfs = {os.path.basename(p): p for p in glob.glob(os.path.join(REF, "*.pdf"))}

bad = []
for item in catalog:
    pdf = item.get("pdf")
    present = bool(pdf) and pdf in pdfs
    if bool(item.get("fulltext")) != present:
        bad.append((item["key"], item.get("fulltext"), present))

hashes = {}
for name, path in pdfs.items():
    with open(path, "rb") as fh:
        hashes.setdefault(hashlib.sha256(fh.read()).hexdigest(), []).append(name)
dups = [v for v in hashes.values() if len(v) > 1]

print("records:", len(catalog))
print("unique fulltext PDFs:", len(hashes))
print("metadata only:", sum(1 for c in catalog if not c.get("fulltext")))
if dups:
    print("DUPLICATE PDFs:", dups)
if bad:
    print("INCONSISTENT:", bad)
if not dups and not bad:
    print("OK: catalog, fulltext flags and PDFs are consistent")
sys.exit(1 if (dups or bad) else 0)
