import json, numpy as np
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
rows=g['rows']
print('ports',list(g['ports']))
for port in g['ports']:
  for k in g['kappas']:
    line=[]
    for d in g['deltas']:
      rr=[r for r in rows if r['port']==port and r['kappa']==k and r['delta']==d]
      ok=sum(1 for r in rr if (r['V'] or 0)>=0.9)
      first=next((r['L'] for r in rr if (r['V'] or 0)>=0.9),None)
      vmax=max([r['V'] or 0 for r in rr])
      line.append('d%2.0f ok%2d/%2d first%2s vmax%.2f'%(d,ok,len(rr),first,vmax))
    print('%-8s k%.1f  %s'%(port,k,' | '.join(line)))
