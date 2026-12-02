import numpy as np,sys,json
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
for L in [8,16,24,32,44]:
 P=s5.mesh(L)
 for k in [0,1]:
  pos,nrm,t,n=s5.target_patch(0,0,P,lam=k); sep,clr=s5.separation_mask(P,pos,4)
  print('L',L,'k',k,'t',np.round(t,2),'n',np.round(n,2),'sep',round(sep.mean(),2))
print('\nold best U_left d30 k1 L24 recompute:')
r=[x for x in json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))['rows'] if (x['port'],x['delta'],x['kappa'],x['L'])==('U_left',30,1,24)][0]
P=s5.mesh(24); pos,nrm,t,n=s5.target_patch(0,0,P,lam=1)
e=m.evaluate(P,np.array(r['tip']),np.array(s5.PORTS['U_left'][0]),30,r['roll'],pos,nrm)
print({k:e[k] for k in ['V','visible','theta','theta_max','inc_ok_frac','usable','usable_hard','depth','ctr']})
