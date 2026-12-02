# Build v5 report from v4 clean base, with data-derived tables and corrected prose.
from pathlib import Path
import json, re, numpy as np
R=Path('sim/results'); D=Path('report/_v4sections')
def L(n): return json.loads((R/n).read_text(encoding='utf-8'))
g50=L('e50_v5_grid.json'); g51=L('e51_v5_dx.json'); g52=L('e52_v5_insertion.json'); g53=L('e53_v5_roll.json'); g54=L('e54_v5_bottleneck.json'); g55=L('e55_v5_closed_loop.json'); g55k0=L('e55_v5_closed_loop_k0.json')
ports=g50['ports']
def firstL(rows,p,cond=lambda r:True): 
    q=[r['L'] for r in rows if r['port']==p and cond(r)]
    return min(q) if q else None
def n_hard(k,de): return sum(r['usable_hard'] for r in g50['rows'] if r['kappa']==k and r['delta']==de)
def table_grid():
    out=[]
    for k in [0.0,1.0]:
        for de in [0.0,30.0,70.0]:
            row=[]
            for p in ports:
                fl=firstL([r for r in g50['rows'] if r['kappa']==k and r['delta']==de],p,lambda r:r['usable_hard'])
                row.append('—' if fl is None else str(int(fl)))
            out.append((k,de,n_hard(k,de),row))
    return out
# e51 U_mid table
def table_dx():
    out=[]
    for k in [0.0,1.0]:
        for de in [0.0,30.0,70.0]:
            row=[]
            for dx in [0,-12,-24,-36]:
                s=[r for r in g51['rows'] if r['port']=='U_mid' and r['kappa']==k and r['delta']==de and r['dx']==dx]
                fh=sum(r['fixed']['usable_hard'] for r in s); rh=sum(r['reaim']['usable_hard'] for r in s)
                row.append('%d/%d'%(fh,len(s)))
                row.append('%d/%d'%(rh,len(s)))
            out.append((k,de,row))
    return out
# e52 main table
def ins_row(de,k):
    s=[r for r in g52['rows'] if r['port']=='U_mid' and r['delta']==de and r['kappa']==k and r['plausible']]
    if not s: return None
    return (len(s),min(r['theta'] for r in s),max(r['theta'] for r in s),min(r['depth'] for r in s),max(r['depth'] for r in s),min(r['V'] for r in s),max(r['V'] for r in s))
# e53 stats
def roll_stat(de,tag):
    s=[r[tag] for r in g53['rows'] if r['delta']==de and r[tag]]
    if not s: return None
    return dict(n=len(s),V=float(np.mean([q['V'] for q in s])),hard=float(np.mean([q['hard'] for q in s])),phi=float(np.median([abs(q['inplane']) for q in s])))
# e55
def cl(name,k='k1'):
    d=g55 if k=='k1' else g55k0
    return d['results']
def ms(q,key): return 1000*q['timing'][key]/q['timing']['n']
print('grid',table_grid())
print('dx',table_dx())
print('ins',[(de,k,ins_row(de,k)) for de in [0,30,70] for k in [0,1]])
print('roll',[(de,tag,roll_stat(de,tag)) for de in [0,30,70] for tag in ['aim_der','aim_raw','up_der','up_raw']])
for k in ['k1','k0']:
 print('CL',k)
 for m,q in cl(k).items(): print(m,'%.1f'%(100*q['succ']),'%.3f'%q['meanV'],'%.1f'%q['Lend'],'%.1f'%q['churn'],'%.2f/%.2f/%.2f'%(ms(q,'grad'),ms(q,'qp'),ms(q,'verify')))