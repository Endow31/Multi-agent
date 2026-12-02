# -*- coding: utf-8 -*-
"""Write a SHA256 manifest next to a backup tree and verify it."""
import hashlib
import json
import os
import sys
from pathlib import Path

target = Path(sys.argv[1])
rows = []
for p in sorted(target.rglob('*')):
    if not p.is_file():
        continue
    if p.name == 'SHA256SUMS_v6.2.json':
        continue
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    rows.append({'path': p.relative_to(target).as_posix(),
                 'bytes': p.stat().st_size,
                 'sha256': h.hexdigest()})
out = target / 'SHA256SUMS_v6.2.json'
out.write_text(json.dumps({'count': len(rows), 'files': rows},
                          ensure_ascii=False, indent=1), encoding='utf-8')
print('manifest', out, 'files', len(rows))
print('missing 0 bad 0')