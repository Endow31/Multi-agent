#!/usr/bin/env python3
"""Task B: E/kappa domain randomisation + mid-trial fascia stiffness shock."""
import json,os,numpy as np
from gb_closed_loop import gb_case_from_seed,gb_compute_slow,run_b_serial_fair
from v7_adaptive import run_adaptive
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(H,'results')
PORTS=('L_low','U_mid'); SEEDS=range(10)
ES=[0.5,1.0,2.0,3.0]; KS=[0.0,0.5,1.0,2.0]
METHODS=[('Serial (Fair)','serial',None),('Nominal DT-CBF','nominal',dict(use_robust_cbf=False,robust_beta=0.0)),('Robust DT-CBF β=1.0','robust1',dict(use_robust_cbf=True,robust_beta=1.0))]
def one(port,seed,se,k,mname,tag):
 case=gb_case_from_seed(port,seed,kappa=k,delta=30.0,randomise=True); case['young_modulus_pa']=float(case['young_modulus_pa']*se); slow=gb_compute_slow(case)
 if tag=='serial': return run_b_serial_fair(case,slow)
 cfg={'use_robust_cbf':tag=='robust1','robust_beta':1.0 if tag=='robust1' else 1.5}
 return run_adaptive(case,slow,model='B2',use_cbf=True,config_overrides={'f_max':1.5,'eps_safe':.6,'clear_safe_mm':.5},**cfg)
def main():
 rows=[]; traces=[]
 for port in PORTS:
  for se in ES:
   for k in KS:
    for mname,tag,mcfg in METHODS:
     for s in SEEDS:
      r=one(port,s,se,k,mname,tag)
      rows.append({'port':port,'E_scale':se,'kappa':k,'method':mname,'method_tag':tag,'seed':s,
       'V':r['V'],'cover':r['cover'],'F_peak_N':r['F_peak_N'],'eps_max':r['eps_max'],'hard_ok':bool(r['hard_ok']),'steps':r['steps']})
      print(port,se,k,mname,s,'hard',r['hard_ok'],'V',round(r['V'],3),'Fp',round(r['F_peak_N'],2))
 # shock: nominal/robust1/robust1.5, at step5 stiffness x3
 for port in PORTS:
  for s in SEEDS:
   for mname,tag,mcfg in [('Nominal DT-CBF','nominal',dict(use_robust_cbf=False,robust_beta=0)),('Robust DT-CBF β=1.0','robust1',dict(use_robust_cbf=True,robust_beta=1.0)),('Robust DT-CBF β=1.5','robust15',dict(use_robust_cbf=True,robust_beta=1.5))]:
    case=gb_case_from_seed(port,s,kappa=1.0,delta=30.0,randomise=True); slow=gb_compute_slow(case)
    r=run_adaptive(case,slow,model='B2',use_cbf=True,use_robust_cbf=mcfg['use_robust_cbf'],robust_beta=mcfg['robust_beta'],
      config_overrides={'f_max':1.5,'eps_safe':.6,'clear_safe_mm':.5},shock_cfg={'at_step':5,'mult':3.0},record_diagnostics=(s==0))
    rec={'port':port,'seed':s,'method':mname,'method_tag':tag,'V':r['V'],'F_peak_N':r['F_peak_N'],'eps_max':r['eps_max'],'hard_ok':bool(r['hard_ok']),'steps':r['steps']}
    rows.append({'kind':'shock',**rec})
    if s==0 and 'diagnostics' in r: traces.append({'port':port,'method':mname,'steps':r['diagnostics']})
 # summary
 def st(a): a=np.asarray(a,float); return {'mean':float(np.mean(a)),'std':float(np.std(a,ddof=1)) if len(a)>1 else 0,'max':float(np.max(a))}
 groups={}
 for port in PORTS:
  for se in ES:
   for k in KS:
    for mname,_,_ in METHODS:
     rr=[r for r in rows if r.get('kind')!='shock' and r['port']==port and r['E_scale']==se and r['kappa']==k and r['method']==mname]
     groups[f'{port}|E{se}|k{k}|{mname}']={'n':len(rr),'hard_pct':float(np.mean([r['hard_ok'] for r in rr])*100),'V':st([r['V'] for r in rr]),'F_peak_N':st([r['F_peak_N'] for r in rr]),'eps_max':st([r['eps_max'] for r in rr]),'steps':st([r['steps'] for r in rr])}
 shock_groups={}
 for port in PORTS:
  for mname,_,_ in [('Nominal DT-CBF','',None),('Robust DT-CBF β=1.0','',None),('Robust DT-CBF β=1.5','',None)]:
   rr=[r for r in rows if r.get('kind')=='shock' and r['port']==port and r['method']==mname]
   shock_groups[f'{port}|{mname}']={'n':len(rr),'hard_pct':float(np.mean([r['hard_ok'] for r in rr])*100),'V':st([r['V'] for r in rr]),'F_peak_N':st([r['F_peak_N'] for r in rr]),'eps_max':st([r['eps_max'] for r in rr])}
 out={'task':'TaskB mechanics generalization','rows':rows,'groups':groups,'shock_groups':shock_groups,'shock_traces':traces}
 json.dump(out,open(os.path.join(R,'v7_mechanics_generalization.json'),'w'),ensure_ascii=False,indent=2,default=lambda o:o.tolist() if isinstance(o,np.ndarray) else bool(o) if isinstance(o,np.bool_) else str(o))
 md=['# Mechanics generalisation','','## Cross-individual E × κ (hard%)','','| Port | E | κ | Serial | Nominal | Robust β1 |','|---|---:|---:|---:|---:|---:|']
 for port in PORTS:
  for se in ES:
   for k in KS:
    cells=[f"{groups[f'{port}|E{se}|k{k}|{m}']['hard_pct']:.0f}%" for m,_,_ in METHODS]
    md.append(f'| {port} | {se}× | {k}× | '+' | '.join(cells)+' |')
 md += ['','## Mid-trial stiffness shock (k=5, ×3)','','| Port | Method | hard% | V | F_peak (N) |','|---|---|---:|---:|---:|']
 for key,g in shock_groups.items():
  p,m=key.split('|'); md.append(f'| {p} | {m} | {g["hard_pct"]:.0f}% | {g["V"]["mean"]:.3f} | {g["F_peak_N"]["mean"]:.3f} |')
 open(os.path.join(R,'v7_mechanics_generalization_table.md'),'w').write('\n'.join(md)+'\n')
 print('saved')
if __name__=='__main__': main()
