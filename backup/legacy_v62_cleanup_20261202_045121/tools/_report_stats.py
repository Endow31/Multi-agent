from pathlib import Path
import json
root = Path('.').resolve()
summ = json.loads(Path('tools/_cleanup_summary.json').read_text(encoding='utf-8'))
arch = Path(summ['dest'])
by = {}
for p in arch.rglob('*'):
    if p.is_file():
        rel = p.relative_to(arch)
        key = rel.parts[0] if len(rel.parts) > 1 else '.'
        by[key] = by.get(key, 0) + 1
print('archive', arch.name, 'files', sum(by.values()), by)
print('backup pre', len(list(Path('backup/v6.2_pre_final_20261202_030622').rglob('*'))))
print('backup final files', sum(1 for p in Path('backup/v6.2_final_20261202_044928').rglob('*') if p.is_file()))