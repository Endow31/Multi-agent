# -*- coding: utf-8 -*-
"""Layered cleanup for v6.2: delete temp junk, archive unreferenced legacy files."""
import argparse
import os
import re
import shutil
import time
from pathlib import Path

ROOT = Path('.').resolve()
BACKUP = ROOT / 'backup'
SIM = ROOT / 'sim'
TOOLS = ROOT / 'tools'
FIG = ROOT / 'figures'
REP = ROOT / 'report'

KEEP_SIM = {p.name for p in SIM.glob('*.py')}
KEEP_TOOLS = {'assemble_v62.py', 'build_report.py', '_build_html.py',
              '_build_docx.py', 'docx_writer.py', 'math_to_html.py',
              'math_to_text.py'}
KEEP_FIG_PREFIX = tuple('fig%d_' % i for i in range(1, 10))
REPORT_KEEP = {'TRO_report.md', 'TRO_report.html', 'TRO_report.docx'}

JUNK_SUFFIX = ('.tmp', '.temp', '.bak', '.log', '.pyc')


def is_junk(p: Path):
    if p.is_dir() and p.name == '__pycache__':
        return True
    if p.is_file() and (p.suffix in JUNK_SUFFIX or p.name.endswith('~')):
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    stamp = time.strftime('%Y%m%d_%H%M%S')
    dest = BACKUP / ('legacy_v62_cleanup_' + stamp)

    junk = []
    for p in sorted(ROOT.rglob('*')):
        if BACKUP in p.parents or p == BACKUP:
            continue
        if is_junk(p):
            junk.append(p)

    arch = set()
    for p in SIM.glob('*.py'):
        if p.name not in KEEP_SIM:
            arch.add(p)
    for p in TOOLS.glob('*'):
        if not p.is_file():
            continue
        if p.name in KEEP_TOOLS:
            continue
        if p.name in ('_cleanup_v62.py', '_sha_manifest.py'):
            continue
        if p.suffix == '.py' or p.suffix in ('.txt', '.json', '.md', '.log'):
            if p not in junk:
                arch.add(p)
    for p in (SIM / 'results').glob('*.json'):
        if not (re.match(r'e6[0-8]_', p.name) or p.name.startswith('e62_v62_')):
            arch.add(p)
    report = (REP / 'TRO_report.md').read_text(encoding='utf-8')
    for p in FIG.glob('*'):
        if p.is_file() and p.suffix == '.png' and p.name.startswith(KEEP_FIG_PREFIX):
            if p.name not in report:
                arch.add(p)
    for p in REP.glob('*.md'):
        if p.name not in REPORT_KEEP and p.name != '_docx_input.md':
            arch.add(p)
    arch = sorted(arch)

    print('junk:', len(junk), ' archive:', len(arch))
    for p in junk:
        print('  DEL ', p.relative_to(ROOT))
    for p in arch:
        print('  ARC ', p.relative_to(ROOT))

    if not args.apply:
        print('\n(dry run; re-run with --apply)')
        return

    del_count = 0
    for p in junk:
        if p.is_dir():
            n = sum(1 for q in p.rglob('*') if q.is_file())
            shutil.rmtree(p, ignore_errors=True)
            del_count += n + 1
        elif p.exists():
            p.unlink()
            del_count += 1
    for p in arch:
        tgt = dest / p.relative_to(ROOT)
        tgt.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(tgt))

    summary = {
        'junk_deleted': del_count,
        'junk_entries': len(junk),
        'archived': len(arch),
        'archived_py': sum(1 for p in arch if p.suffix == '.py'),
        'archived_results': sum(1 for p in arch if p.parent.name == 'results'),
        'archived_figures': sum(1 for p in arch if p.parent.name == 'figures'),
        'archived_reports': sum(1 for p in arch if p.parent.name == 'report'),
        'dest': str(dest),
    }
    (ROOT / 'tools' / '_cleanup_summary.json').write_text(
        __import__('json').dumps(summary, ensure_ascii=False, indent=1),
        encoding='utf-8')
    print('\n' + __import__('json').dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()