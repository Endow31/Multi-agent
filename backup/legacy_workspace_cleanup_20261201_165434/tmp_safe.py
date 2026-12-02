from pathlib import Path
t=Path('sim/exp_v5_closed_loop.py').read_text(encoding='utf-8')
print(t[t.find('def project_safe'):t.find('def run(')])