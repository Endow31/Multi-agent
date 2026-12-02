import re
from pathlib import Path
t=Path("report/TRO_report.md").read_text(encoding="utf-8")
imgs=re.findall(r"!\[([^\]]*)\]\(([^)]+)\)",t)
print("IMAGES", len(imgs))
for alt,p in imgs: print(" ", p, "|", alt[:70])
nums=[int(x) for x in re.findall(r"!\[图 (\d+)",t)]
print("FIGNUMS",nums)
refs=sorted({int(x) for x in re.findall(r"图 (\d+)",t)})
print("REFS",refs, "dangling", sorted(set(refs)-set(nums)))
print("BOM", t.startswith("\ufeff"), "U+FFFD", "\ufffd" in t, "tabs", any("\t" in l for l in t.splitlines()))
print("dollar", t.count("$$"), "frac", t.count("\\frac"))
print("unescaped theta", [ (i,l[:120]) for i,l in enumerate(t.splitlines(),1) if "heta" in l and "\\theta" not in l][:5])
