from pathlib import Path
import json
root = Path('.')
files = [p for p in root.iterdir() if p.is_file()]
summary = {
 'root_locked_leftovers': [p.name for p in files if p.name in ('_aa.txt','_copy.txt','_write_test.py')],
 'sim_py': sorted(p.name for p in Path('sim').glob('*.py')),
 'tools_py': sorted(p.name for p in Path('tools').glob('*.py')),
 'figures': sorted(p.name for p in Path('figures').glob('*.png')),
 'results': sorted(p.name for p in Path('sim/results').glob('*.json')),
 'animations': sorted(p.name for p in Path('figures/animations').glob('*')),
}
(Path('tools') / '_final_inventory.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=1))