from pathlib import Path
t=Path('sim/scene_v5.py').read_text(encoding='utf-8').splitlines()
for i,l in enumerate(t,1):
 if 130<=i<=445: print(f'{i}: {l}')