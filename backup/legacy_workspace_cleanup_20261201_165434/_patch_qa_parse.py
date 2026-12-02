# -*- coding: utf-8 -*-
from pathlib import Path
p = Path("sim/qa_report_v6.py")
t = p.read_text(encoding="utf-8")
old = '''def ms_from_cell(s):
    return float(s.replace("**", "").replace("ms/步", "").strip())

def sec_from_cell(s):
    return float(s.replace("**", "").replace(" s", "").replace("s", "").strip())'''
new = '''def ms_from_cell(s):
    s = s.replace("**", "").replace("ms/步", "").replace("ms", "").strip()
    return float(s)

def sec_from_cell(s):
    s = s.replace("**", "").replace("s（一次）", "").replace("s", "").strip()
    return float(s)'''
if old not in t:
    raise SystemExit("parser anchor not found")
t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8", newline="\n")
print("patched parsers")
