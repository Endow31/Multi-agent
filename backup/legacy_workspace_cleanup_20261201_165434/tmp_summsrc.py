from pathlib import Path
p=Path('sim/exp_v5_summary.py'); t=p.read_text(encoding='utf-8')
print(t[t.find('def roll_stats'):t.find('def closed_stats')])
print('\n---main---')
print(t[t.find('def main'):])