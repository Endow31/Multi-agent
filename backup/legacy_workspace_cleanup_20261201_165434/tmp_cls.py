import json
from pathlib import Path
g=json.loads(Path('sim/results/e54_v5_bottleneck.json').read_text(encoding='utf-8'))
from collections import Counter
print('all classes',Counter(r['cls'] for r in g['rows']))
for k in [0.0,1.0]:
 print('k',k,Counter(r['cls'] for r in g['rows'] if r['kappa']==k))
 print('why',Counter(r['why'] for r in g['rows'] if r['kappa']==k and r['cls']=='no_pose').most_common(5))
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  print('k de sub',k,de,Counter(r['cls'] for r in g['rows'] if r['kappa']==k and r['delta']==de and r['cls']!='no_pose'))