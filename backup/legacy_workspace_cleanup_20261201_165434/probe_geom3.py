import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
for L in (28,32,36,40,44):
    P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
    print('\nL',L,'ROI',np.round(t,1))
    for beta in (22,28,34):
        u=s5.access_dir('U_mid',beta,180)
        for portdist in (200,220):
            port=t-portdist*u
            for tipdist in (60,80,100,120):
                C=t-tipdist*u
                if C[2]<2: continue
                for d in (0,30,70):
                    best=None
                    for r in s5.roll_for_downward(u,d):
                        e=m.evaluate(P,C,port,d,r,pos,nrm)
                        key=(e['V'],e['ctr'])
                        if best is None or key>best[0]: best=(key,r,e)
                    if best and best[0][0]>0.5:
                        _,r,e=best
                        print(' b%d pd%d td%d d%d r%5.0f V%.2f vis%.2f th%.1f dep%.1f'%(beta,portdist,tipdist,d,r,e['V'],e['visible'],e['theta'] or -1,e['depth']))
