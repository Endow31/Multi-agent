#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Task 2: full sensitivity sweep for active-subspace robust DT-CBF (Theorem 1)."""
from __future__ import annotations
import json, os, sys
import numpy as np
from scipy.stats import wilcoxon

from gb_closed_loop import gb_case_from_seed, gb_compute_slow
from closed_loop_methods import case_from_seed, compute_slow
from v7_adaptive import run_adaptive

HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,'results')
OUT=os.path.join(RES,'v7_robust_cbf_sweep.json'); MD=os.path.join(RES,'v7_robust_cbf_table.md')
SCEN=('B1|L_low','B2|L_low','B2|U_mid')
VARIANTS=[('Nominal','nominal',dict(use_robust_cbf=False,robust_beta=0.0)),
          ('Robust_beta0.5','robust',dict(use_robust_cbf=True,robust_beta=0.5)),
          ('Robust_beta1.0','robust',dict(use_robust_cbf=True,robust_beta=1.0)),
          ('Robust_beta1.5','robust',dict(use_robust_cbf=True,robust_beta=1.5)),
          ('FullP_Robust_beta1.0','fullp',dict(use_robust_cbf=True,robust_beta=1.0,robust_active_subspace=False))]
SEEDS=range(10)

def exact_cfg(bench):
    if bench=='B1': return dict(f_max=0.30,eps_safe=0.35,clear_safe_mm=0.50)
    return dict(f_max=1.50,eps_safe=0.60,clear_safe_mm=0.50)

def run_one(scn,seed,cfg):
    bench,port=scn.split('|')
    if bench=='B1':
        case=case_from_seed(port,seed,kappa=1.0,delta=30.0,randomise=True); slow=compute_slow(case,with_seed=True)
    else:
        case=gb_case_from_seed(port,seed,kappa=1.0,delta=30.0,randomise=True); slow=gb_compute_slow(case)
    kw=dict(cfg); kw.pop('use_robust_cbf',None); kw.pop('robust_beta',None); kw.pop('robust_active_subspace',None)
    return run_adaptive(case,slow,model=bench,use_cbf=True,
                        use_robust_cbf=bool(cfg.get('use_robust_cbf',False)),
                        robust_beta=float(cfg.get('robust_beta',1.5)),
                        robust_active_subspace=cfg.get('robust_active_subspace',True),
                        config_overrides={**exact_cfg(bench),**kw},
                        record_diagnostics=(seed==0))

def stats(a):
    a=np.asarray(a,float); return {'mean':float(np.mean(a)),'std':float(np.std(a,ddof=1)) if len(a)>1 else 0.0,'median':float(np.median(a))}

def wil(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float)
    if np.allclose(a,b): return {'p':1.0,'median_diff':0.0,'n':len(a)}
    try: p=float(wilcoxon(a,b,zero_method='wilcox',alternative='two-sided').pvalue)
    except Exception: p=None
    return {'p':p,'median_diff':float(np.median(a-b)),'n':len(a)}

def main():
    rows=[]; traces=[]
    for scn in SCEN:
        for vname,layer,cfg in VARIANTS:
            for s in SEEDS:
                try:
                    r=run_one(scn,s,cfg)
                    rec={'scenario':scn,'variant':vname,'layer':layer,'seed':s,
                         'V':r['V'],'cover':r['cover'],'F_peak_N':r['F_peak_N'],'F_final_N':r['F_final_N'],
                         'eps_max':r['eps_max'],'hard_ok':bool(r['hard_ok']),'steps':r['steps'],
                         'rescue_count':r['rescue_count'],'step_total_ms':r['step_total_ms']}
                    rows.append(rec)
                    if s==0 and 'diagnostics' in r: traces.append({'scenario':scn,'variant':vname,'seed':0,'steps':r['diagnostics']})
                    print(f"[{scn} {vname} s={s}] V={r['V']:.3f} hard={r['hard_ok']} Fp={r['F_peak_N']:.3f} eps={r['eps_max']:.3f}")
                except Exception as e:
                    print('ERROR',scn,vname,s,type(e).__name__,e)
                    rows.append({'scenario':scn,'variant':vname,'layer':layer,'seed':s,'error':f'{type(e).__name__}: {e}'})
    groups={}
    for scn in SCEN:
        groups[scn]={}
        for vname,_,_ in VARIANTS:
            rr=[r for r in rows if r['scenario']==scn and r['variant']==vname and 'error' not in r]
            if not rr: continue
            groups[scn][vname]={'n':len(rr),'V':stats([r['V'] for r in rr]),'cover':stats([r['cover'] for r in rr]),
                'F_peak_N':stats([r['F_peak_N'] for r in rr]),'eps_max':stats([r['eps_max'] for r in rr]),
                'hard_ok_rate_pct':float(np.mean([r['hard_ok'] for r in rr])*100),
                'steps':stats([r['steps'] for r in rr]),'step_total_ms':stats([r['step_total_ms'] for r in rr]),
                'rescue_mean':float(np.mean([r['rescue_count'] for r in rr]))}
    tests={}
    for scn in SCEN:
        base={r['seed']:r for r in rows if r['scenario']==scn and r['variant']=='Nominal' and 'error' not in r}
        for vname,_,_ in VARIANTS[1:]:
            cur={r['seed']:r for r in rows if r['scenario']==scn and r['variant']==vname and 'error' not in r}
            seeds=sorted(set(base)&set(cur))
            tests[f'{scn}|{vname}_vs_Nominal']={m:wil([cur[s][m] for s in seeds],[base[s][m] for s in seeds]) for m in ('V','F_peak_N','eps_max')}
    out={'task':'Task2 Theorem1 robust CBF sweep','scenarios':list(SCEN),'seeds':list(SEEDS),
         'hard_limits':{'B1':{'F':0.30,'eps':0.35,'clear':0.50},'B2':{'F':1.50,'eps':0.60,'clear':0.50}},
         'rows':rows,'groups':groups,'tests':tests,'traces':traces}
    json.dump(out,open(OUT,'w'),ensure_ascii=False,indent=2,default=lambda o:o.tolist() if isinstance(o,np.ndarray) else bool(o) if isinstance(o,np.bool_) else str(o))
    lines=['# Theorem 1 robust DT-CBF sensitivity (exact physical limits)','']
    for scn in SCEN:
        lines += [f'## {scn}','','| Variant | V | cover | F_peak (N) | eps_max | hard% | steps | ms/step |','|---|---:|---:|---:|---:|---:|---:|---:|']
        for vname,_,_ in VARIANTS:
            g=groups[scn].get(vname)
            if g: lines.append(f"| {vname} | {g['V']['mean']:.3f} | {g['cover']['mean']:.3f} | {g['F_peak_N']['mean']:.3f} | {g['eps_max']['mean']:.3f} | {g['hard_ok_rate_pct']:.0f}% | {g['steps']['mean']:.1f} | {g['step_total_ms']['mean']:.1f} |")
        lines += ['']
    lines += ['## Wilcoxon vs Nominal']+[f"- {k}: p(V)={v['V']['p']}, p(Fp)={v['F_peak_N']['p']}, p(eps)={v['eps_max']['p']}" for k,v in tests.items()]
    open(MD,'w',encoding='utf-8').write('\n'.join(lines)+'\n')
    print('[saved]',OUT,MD)

if __name__=='__main__': main()
