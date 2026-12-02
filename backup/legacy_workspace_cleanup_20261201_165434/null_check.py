import io,re
s=io.open('sim/results/e50_v5_grid.json',encoding='utf-8').read()
print(len(s))
import json
d=json.loads(s)
# null rows cause? inspect U_left 0
for r in d['rows']:
 if r['port']=='U_left' and r['kappa']==0 and r['delta']==0:
  print(r['L'],r['V'],r['beta'],r['theta'],r['cover'],r['visible'],r['usable_hard'])
