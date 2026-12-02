import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
P=s5.mesh(32); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
print('ROI',np.round(t,1))
for name in s5.PORTS:
    port=np.array(s5.PORTS[name][0]); u=s5.access_dir(name)
    print('\n%s port=%s beta=%.1f'%(name,np.round(port,1),np.degrees(np.arcsin(-u[2]))))
    for tip in (60,80,100,120,140):
        C=port+tip*u
        if C[2]<0: continue
        dep=np.linalg.norm(t-C)
        for d in (0,30,70):
            rs=s5.roll_for_downward(u,d)
            best=None
            for r in rs:
                e=m.evaluate(P,C,port,d,r,pos,nrm)
                if best is None or e['V']>best[1]['V']: best=(r,e)
            if best and best[1]['V']>0.1:
                r,e=best
                print('  tip%.0f C%s dep%.0f d%d r%.0f V%.2f vis%.2f th%.1f depax%.1f'%(tip,np.round(C,1),dep,d,r,e['V'],e['visible'],e['theta'] or -1,e['depth']))
