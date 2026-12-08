import json,os,numpy as np
from gb_closed_loop import gb_case_from_seed,gb_compute_slow
from v7_adaptive import run_adaptive
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(H,'results'); p=os.path.join(R,'v7_mechanics_generalization.json'); d=json.load(open(p))
rows=[]; traces=[]
for port in ('L_low','U_mid'):
 for s in range(10):
  for name,tag,beta in (('Nominal DT-CBF','nominal',0.0),('Robust DT-CBF β=1.0','robust1',1.0),('Robust DT-CBF β=1.5','robust15',1.5)):
   c=gb_case_from_seed(port,s,kappa=1.,delta=30.,randomise=True); sl=gb_compute_slow(c)
   r=run_adaptive(c,sl,model='B2',use_cbf=True,use_robust_cbf=tag!='nominal',robust_beta=beta,config_overrides={'f_max':1.5,'eps_safe':.6,'clear_safe_mm':.5},shock_cfg={'at_step':5,'mult':3.0},record_diagnostics=(s==0))
   rows.append({'kind':'shock','port':port,'seed':s,'method':name,'method_tag':tag,'V':r['V'],'F_peak_N':r['F_peak_N'],'eps_max':r['eps_max'],'hard_ok':bool(r['hard_ok']),'steps':r['steps']})
   if s==0 and 'diagnostics' in r: traces.append({'port':port,'method':name,'steps':r['diagnostics']})
   print(port,name,s,'hard',r['hard_ok'],'Fp',round(r['F_peak_N'],2))
# replace shock rows
d['rows']=[x for x in d['rows'] if x.get('kind')!='shock']+rows; d['shock_traces']=traces
sg={}
for port in ('L_low','U_mid'):
 for name in ('Nominal DT-CBF','Robust DT-CBF β=1.0','Robust DT-CBF β=1.5'):
  rr=[x for x in rows if x['port']==port and x['method']==name]
  sg[f'{port}|{name}']={'n':len(rr),'hard_pct':float(np.mean([x['hard_ok'] for x in rr])*100),'V':{'mean':float(np.mean([x['V'] for x in rr]))},'F_peak_N':{'mean':float(np.mean([x['F_peak_N'] for x in rr]))},'eps_max':{'mean':float(np.mean([x['eps_max'] for x in rr]))}}
d['shock_groups']=sg
json.dump(d,open(p,'w'),ensure_ascii=False,indent=2,default=lambda o:o.tolist() if isinstance(o,np.ndarray) else bool(o) if isinstance(o,np.bool_) else str(o))
print('updated')
