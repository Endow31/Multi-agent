import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
for name in s5.PORTS:
    port=np.array(s5.PORTS[name][0]); u=s5.access_dir(name)
    print(name,'port',np.round(port,1),'beta',round(float(np.degrees(np.arcsin(-u[2]))),1))
P=s5.mesh(32); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
print('target',np.round(t,1),'normal',np.round(n,2))
for name in s5.PORTS:
    port=np.array(s5.PORTS[name][0]); u=s5.access_dir(name)
    for st in (95,85,75,65,55):
        C=port+st*u
        for d in (0,30,70):
            best=None
            for r in np.arange(-180,180,2.5):
                ax=s5.roll_axis(s5.unit(C-port),d,r)
                if ax[2]>=-0.05: continue
                e=m.evaluate(P,C,port,d,r,pos,nrm)
                key=(e['V'],e['ctr'])
                if best is None or key>best[0]: best=(key,r,e)
            if best and best[0][0]>0.05:
                _,r,e=best
                print('%-7s d%2d s%2d C%s r%4.0f V%.2f vis%.2f th%.1f dep%.1f roll%.0f'%(name,d,st,np.round(C,1),r,e['V'],e['visible'],e['theta'] or -1,e['depth'],e['roll']))
