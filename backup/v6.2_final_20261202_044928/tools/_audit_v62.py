# -*- coding: utf-8 -*-
"""Static dependency audit before workspace cleanup (read-only)."""
import ast
import json
import os
from pathlib import Path

ROOT = Path('.')
SIM = ROOT / 'sim'
TOOLS = ROOT / 'tools'
active_sim = sorted(SIM.glob('*.py'))
active_tools = sorted(p for p in TOOLS.glob('*.py'))
report = (ROOT / 'report' / 'TRO_report.md').read_text(encoding='utf-8')

imports = {}
read_files = {}
for p in active_sim + active_tools:
    try:
        tree = ast.parse(p.read_text(encoding='utf-8-sig'))
    except Exception as exc:
        print('PARSE_FAIL', p, exc)
        continue
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                mods.add(a.name.split('.')[0])
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split('.')[0])
    imports[str(p)] = sorted(mods)
    txt = p.read_text(encoding='utf-8-sig')
    got = set()
    for pat in ("e62_v62_", "e60_v6", "e61_v6", "e63_v6", "e64_v6",
                "e65_v6", "e66_v6", "e67_v6", "e68_v6", "fig31", "fig32",
                "fig33", "fig34", "fig35", "fig36", "fig37", "fig38"):
        if pat in txt:
            got.add(pat)
    read_files[str(p)] = sorted(got)

local = {p.stem for p in active_sim}
missing = {}
for p, mods in imports.items():
    bad = [m for m in mods if m not in local and m not in {
        'os', 'sys', 'json', 'time', 'math', 're', 'ast', 'subprocess',
        'tempfile', 'shutil', 'zipfile', 'pathlib', 'functools', 'itertools',
        'collections', 'dataclasses', 'typing', '__future__', 'textwrap',
        'numpy', 'scipy', 'matplotlib', 'PIL', 'imageio_ffmpeg', 'docx'}]
    if bad:
        missing[p] = bad

sim_mods = set(local)
imported_by_active = set()
for mods in imports.values():
    imported_by_active |= (set(mods) & sim_mods)

report_figs = sorted(set(x.split(')')[0] for x in report.split('../')[1:]
                        if x.startswith('figures/') and x.split(')')[0].endswith('.png')))
backup_files = sorted(p.name for p in (ROOT / 'backup').glob('*'))

summary = {
    'active_py_count': len(active_sim) + len(active_tools),
    'sim_py': [p.name for p in active_sim],
    'tools_py': [p.name for p in active_tools],
    'imported_sim_modules': sorted(imported_by_active),
    'missing_imports': missing,
    'report_figure_refs': report_figs,
    'backup_dirs': backup_files,
}
(ROOT / 'tools' / '_dependency_audit.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=1))