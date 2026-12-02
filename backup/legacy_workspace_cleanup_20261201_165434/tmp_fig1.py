from pathlib import Path
t=Path('sim/make_fig_v5_scene.py').read_text(encoding='utf-8').splitlines()
for i,l in enumerate(t,1):
 if 70<=i<=170: print(f'{i}: {l}')