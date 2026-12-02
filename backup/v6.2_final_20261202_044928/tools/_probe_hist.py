import sys, os, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis
s62.set_kappa(1.0)
f = tis.model()
bed = tis.FasciaBed(f)
for xg in (72,64,58):
  for psi in (55,75,100):
    g=f.node_at(xg,-20)
    st=f.solve_pull(g,psi,16,0,0); P=st.P; H=bed.host
    c=bed.P_deep.mean(0)
    r0=(P[H,:2]-c[:2]); r00=(f.P0[H,:2]-c[:2])
    a=np.sum(r00[:,0]*r[:,1]-r00[:,1]*r[:,0]) if False else 0
    print('x',xg,'psi',psi,'host y span',P[H,1].min().round(2),P[H,1].max().round(2),
          'host x span',P[H,0].min().round(2),P[H,0].max().round(2))
