import json, os, sys
from pathlib import Path
sys.path.insert(0,'sim')
import numpy as np
import scene_v6 as s6
import metrics_v5 as m
port=np.asarray(s6.PORTS['U_mid'][0],float)
for kappa in (1.0,0.0):
  print('=== kappa',kappa)
  for psi in (60.,64.,68.,72.,76.,80.,90.,100.,120.):
    pos,nrm,t,n=s6.target_patch(psi,16.0,lam=kappa)
    best=None
    for beta in np.arange(20,35.1,1.5):
      for s in np.arange(70,220.1,5):
        for roll in (-25,-20,-15,-10,-5,0,5,10,15,20,25):
          u=np.array([np.cos(np.deg2rad(beta))*np.cos(np.deg2rad(180.0)),np.cos(np.deg2rad(beta))*np.sin(np.deg2rad(180.0)),-np.sin(np.deg2rad(beta))])
          C=port+s*u
          if not (0<=C[2]<=115): continue
          if not s6.s5.is_downward_bevel(u,30.0,roll): continue
          if s6.clearance_along_shaft(C,port,psi,16.0)<=0: continue
          if s6.sight_rod_clearance(C,t,psi,16.0)<=0: continue
          e=s6.evaluate(C,port,30.0,roll,pos,nrm,psi,16.0,kappa=kappa)
          if e['inc_ok_frac']<m.MIN_INC_FRAC: continue
          key=((1 if e['usable_hard'] else 0),e['V'])
          if best is None or key>best[0]: best=(key,beta,s,roll,e['V'],e['theta'],e['depth'],e['beta'])
    print('psi',psi,'best',None if best is None else tuple([round(float(x),3) if x is not None else None for x in best[1:]]))
