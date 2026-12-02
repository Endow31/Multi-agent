import json
d=json.load(open('sim/results/e52_v5_insertion.json',encoding='utf-8'))
rows=d['rows']
print('kappas',set(r['kappa'] for r in rows),'L',set(r['L'] for r in rows),'ports',set(r['port'] for r in rows))
print(json.dumps(rows[0],ensure_ascii=False)[:500])
have=[r for r in rows if r['V'] is not None]
print('valid',len(have))
for r in have[:10]: print(r['port'],r['delta'],r['kappa'],r['L'],r['ds'],r['V'],r['theta'])
