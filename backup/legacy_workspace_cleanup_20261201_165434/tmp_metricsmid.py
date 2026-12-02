from pathlib import Path
t=Path('sim/metrics_v5.py').read_text(encoding='utf-8')
for i,l in enumerate(t.splitlines(),1):
 if 100<=i<=230: print(f'{i}: {l}')