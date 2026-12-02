import json
from pathlib import Path
d=json.loads(Path('sim/results/e62_v62_compare.json').read_text(encoding='utf-8'))
print('wall',round(d['wall_sec'],1),'skipped',d['skipped_no_framing'])
for m in d['methods']:
 s=d['summary'][m]
 print(f"{m:12s} succ {100*s['success']['mean']:5.1f}%  V {s['V']['mean']:.4f}  F {s['F_peak']['mean']:.4f}  Ltr {s['L_trocar']['mean']:.2f}")
print('\nport split')
for p in d['ports']:
 for m in d['methods']:
  rows=[r for r in d['methods'][m] if r['port']==p]
  print(f"{p:8s} {m:12s} {100*sum(r['hard'] for r in rows)/len(rows):5.1f}% V {sum(r['V'] for r in rows)/len(rows):.3f}")
 print()
