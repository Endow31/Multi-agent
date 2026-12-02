import json
d=json.load(open('sim/results/e52_v5_insertion.json',encoding='utf-8'))
rows=d['rows']
print([ (r['port'],r['kappa'],r['L']) for r in rows if r['L']==36 and r['V'] is not None][:5])
from collections import Counter
print(Counter((r['port'],r['kappa'],r['L']) for r in rows if r['V'] is not None))
