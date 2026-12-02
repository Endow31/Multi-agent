from pathlib import Path
import hashlib, json
root = Path('backup/v6.2_final_20261202_044928')
rows = []
for p in sorted(root.rglob('*')):
    if not p.is_file() or p.name == 'SHA256SUMS_v6.2.json':
        continue
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    rows.append({'path': p.relative_to(root).as_posix(),
                 'bytes': p.stat().st_size, 'sha256': h.hexdigest()})
(root / 'SHA256SUMS_v6.2.json').write_text(
    json.dumps({'count': len(rows), 'files': rows}, ensure_ascii=False, indent=1),
    encoding='utf-8')
print('refreshed', len(rows))