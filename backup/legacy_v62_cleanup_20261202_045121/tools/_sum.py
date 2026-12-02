from pathlib import Path
import json
root = Path('.')
files = [p for p in root.iterdir() if p.is_file()]
old = [p.name for p in files if p.name in ('_aa.txt', '_copy.txt', '_write_test.py')]
print('root files:', [p.name for p in files])
print('locked leftovers:', old)
(Path('tools') / '_final_summary.json').write_text(json.dumps({
    'root_files': [p.name for p in files],
    'locked_leftovers': old,
}, ensure_ascii=False, indent=1), encoding='utf-8')