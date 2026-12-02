import sys, numpy as np, json
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
from collections import Counter

def diag(port_name,de,k,L):
 P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=k); port=np.array(s5.PORTS[port_name][0],float); u0=s5.access_dir(port_name)
 cnt=Counter(); best=(None,-1)
 dirs=s5._search_dirs(u0,50,8,24)
 for u in dirs:
  for s_ins in np.linspace(60,240,23):
   C=port+s_ins*u; r=s5.upright_roll(u,de) if de<=1e-9 else s5.best_roll(u,de,C,t)
   uu=s5.unit(C-port); beta=float(np.degrees(np.arcsin(abs(uu[2]))))
   if not (0<=C[2]<=85): cnt['Cz']+=1; continue
   ax=s5.roll_axis(uu,de,r)
   if ax[2]>=-1e-6: cnt['down']+=1; continue
   if np.linalg.norm(C-t)<35: cnt['near']+=1; continue
   cl=m.clearance_along_shaft(P,C,port)
   if cl<=0: cnt['clearance']+=1; continue
   e=m.evaluate(P,C,port,de,r,pos,nrm,kappa=k)
   if not np.isfinite(e['depth']) or not (35<=e['depth']<=130): cnt['depth']+=1; continue
   if e['inc_ok_frac']<m.MIN_INC_FRAC: cnt['incidence']+=1; continue
   cnt['evaluated']+=1
   if e['V']>best[1]: best=(dict(V=e['V'],theta=e['theta'],beta=beta,depth=e['depth'],cover=e['cover'],inc=e['inc_ok_frac'],ctr=e['ctr'],C=C,r=r,cl=cl),e['V'])
 print('\n',port_name,de,k,L,'counts',dict(cnt))
 print(' best',best)
for args in [('U_mid',0.0,1.0,16),('U_mid',0.0,1.0,8),('L_low',0.0,0.0,20),('U_left',70.0,0.0,20)]:
 diag(*args)