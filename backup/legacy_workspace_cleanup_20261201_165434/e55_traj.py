import json
d=json.load(open('sim/results/e55_v5_closed_loop.json',encoding='utf-8'))
for m,v in d['results'].items():
 print(m,[round(r['V'],2) if r['V'] is not None else None for r in v['rows']])
