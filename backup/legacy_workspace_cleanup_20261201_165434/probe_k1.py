import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
P=s5.mesh(40); pos,nrm,t,n=s5.target_patch(0,0,P,lam=1)
print('t',t,'n',n,'flap',s5.flap_height(P,38,0))
for C in ([80,0,20],[90,0,30],[70,0,25],[100,0,40]):
  C=np.array(C,float)
  for d in (0,30,70):
    best=None
    port=np.array([-80.,0,62.])
    u=(C-port)/np.linalg.norm(C-port)
    for r in np.arange(-180,180,2.5):
      e=m.evaluate(P,C,port,d,r,pos,nrm)
      if best is None or e['V']>best[1]['V']: best=(r,e)
    r,e=best
    print('C',C,'d',d,'r',r,'V%.2f vis%.2f fov%.2f th%.1f'%(e['V'],e['visible'],e['fov'],e['theta'] or -1))
