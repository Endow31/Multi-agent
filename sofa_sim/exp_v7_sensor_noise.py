#!/usr/bin/env python3
"""Task A: sensor-noise/delay stress test; hard safety from true noiseless SOFA state."""
import json,os,numpy as np
from gb_closed_loop import gb_case_from_seed,gb_compute_slow
from v7_adaptive import run_adaptive
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,'results')
PORT=('L_low','U_mid'); SEEDS=range(10)
METHODS=[('Nominal DT-CBF','nominal',dict(use_robust_cbf=False,robust_beta=0.0)),
         ('Robust DT-CBF β=1.0','robust1',dict(use_robust_cbf=True,robust_beta=1.0)),
         ('Robust DT-CBF β=1.5','robust15',dict(use_robust_cbf=True,robust_beta=1.5))]
NOISE=[
 ('Clean',None,0),
 ('Mild (Hardware-Nominal)',dict(sigma_O=.5,sigma_h=.5,sigma_F=.02,sigma_eps=.015,sigma_d=.15),0),
 ('Moderate (2x + 1-step delay)',dict(sigma_O=1.0,sigma_h=1.0,sigma_F=.05,sigma_eps=.03,sigma_d=.30),1),
 ('Severe (3x + delay + 10% outlier)',dict(sigma_O=1.5,sigma_h=1.5,sigma_F=.08,sigma_eps=.05,sigma_d=.40,outlier_frac=.10),1)]
def run(scn,seed,mcfg,noise,delay):
 port=scn.split('|')[1]; case=gb_case_from_seed(port,seed,kappa=1.0,delta=30.0,randomise=True); slow=gb_compute_slow(case)
 return run_adaptive(case,slow,model='B2',use_cbf=True,use_robust_cbf=mcfg.get('use_robust_cbf',False),
  robust_beta=mcfg.get('robust_beta',1.5),config_overrides={'f_max':1.50,'eps_safe':.60,'clear_safe_mm':.50},
  sensor_noise=noise,obs_delay_steps=delay)
def stats(a): a=np.asarray(a,float); return {'mean':float(np.mean(a)),'std':float(np.std(a,ddof=1)),'max':float(np.max(a))}
def main():
 rows=[]
 for port in PORT:
  scn=f'B2|{port}'
  for lvl,noise,delay in NOISE:
   for mname,tag,mcfg in METHODS:
    for s in SEEDS:
     r=run(scn,s,mcfg,noise,delay)
     rows.append({'port':port,'noise_level':lvl,'method':mname,'method_tag':tag,'seed':s,
                  'V':r['V'],'cover':r['cover'],'F_peak_N':r['F_peak_N'],'eps_max':r['eps_max'],
                  'hard_ok':bool(r['hard_ok']),'steps':r['steps'],'step_total_ms':r['step_total_ms']})
     print(scn,lvl,mname,s,'hard',r['hard_ok'],'V',round(r['V'],3),'Fp',round(r['F_peak_N'],3))
 groups={}
 for port in PORT:
  for lvl,_,_ in NOISE:
   for mname,_,_ in METHODS:
    rr=[r for r in rows if r['port']==port and r['noise_level']==lvl and r['method']==mname]
    groups[f'{port}|{lvl}|{mname}']={'n':len(rr),'hard_pct':float(np.mean([r['hard_ok'] for r in rr])*100),
      'V':stats([r['V'] for r in rr]),'F_peak_N':stats([r['F_peak_N'] for r in rr]),
      'eps_max':stats([r['eps_max'] for r in rr]),'steps':stats([r['steps'] for r in rr]),
      'step_total_ms':stats([r['step_total_ms'] for r in rr])}
 out={'task':'TaskA sensor noise/delay','rows':rows,'groups':groups,'n_trials':len(rows)}
 json.dump(out,open(os.path.join(RES,'v7_sensor_noise_stress.json'),'w'),ensure_ascii=False,indent=2,default=lambda o:o.tolist() if isinstance(o,np.ndarray) else bool(o) if isinstance(o,np.bool_) else str(o))
 md=['# Sensor noise / delay stress test','','| Port | Noise | Method | true hard% | V | F_peak (N) | eps_max |','|---|---|---|---:|---:|---:|---:|']
 for k,g in groups.items():
  p,l,m=k.split('|'); md.append(f'| {p} | {l} | {m} | {g["hard_pct"]:.0f}% | {g["V"]["mean"]:.3f} | {g["F_peak_N"]["mean"]:.3f} | {g["eps_max"]["mean"]:.3f} |')
 open(os.path.join(RES,'v7_sensor_noise_table.md'),'w').write('\n'.join(md)+'\n')
 print('saved')
if __name__=='__main__': main()
