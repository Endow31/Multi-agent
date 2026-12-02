import sys, json, time, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
LS=[20,24,28,32,36,40,44]
DXS=[0,-12,-24]
out=[]
t0=time.perf_counter()
for name in s5.PORTS:
    port=np.array(s5.PORTS[name][0]); u=s5.access_dir(name)
    for d in s5.DELTAS:
        for L in LS:
            P=s5.mesh(L)
            for lam in (0.0,1.0):
                pos,nrm,t,n=s5.target_patch(0,0,P,lam=lam)
                # best over tip position and roll
                best=None
                for tip in (70,90,110,130,150):
                    C=port+tip*u
                    if C[2]<0: continue
                    for r in s5.roll_for_downward(u,d):
                        e=m.evaluate(P,C,port,d,r,pos,nrm)
                        if best is None or e['V']>best['V']: best=e
                out.append(dict(port=name,delta=d,L=L,lam=lam,beta=s5.PORTS[name][1],
                     V=(None if best is None else float(best['V'])),
                     vis=(None if best is None else float(best['visible'])),
                     theta=(None if best is None else best['theta']),
                     depth=(None if best is None else float(best['depth']))))
print('rows',len(out),'sec',round(time.perf_counter()-t0,1))
for port in s5.PORTS:
    for d in s5.DELTAS:
        v=[r['V'] for r in out if r['port']==port and r['delta']==d and r['lam']==0]
        print('%-8s d%2d lam0 maxV %.2f firstL %s'%(port,d,max([x or 0 for x in v]), next((r['L'] for r in out if r['port']==port and r['delta']==d and r['lam']==0 and (r['V'] or 0)>=0.9),None)))
json.dump(out,open(r'sim/results/e50_v5_grid_probe.json','w'),indent=1)
