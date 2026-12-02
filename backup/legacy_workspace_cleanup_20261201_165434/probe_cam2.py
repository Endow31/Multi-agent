import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m, flap_v5 as f5
for L in (16,24,28,36,44):
    P=s5.mesh(L)
    pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
    print('\nL',L,'t',np.round(t,2),'flap at ROI',np.round(s5.flap_height(P,38,0)[0],1))
    for beta,az,slen in [(28,0,110),(25,0,100),(30,0,120),(28,-18,110),(28,18,110)]:
        b=np.deg2rad(beta); a=np.deg2rad(az)
        u=np.array([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),-np.sin(b)])
        port=t-slen*u
        for st in (80,70,60,50):
            C=port+st*u
            if C[0] > 38: continue
            for d in (0,30,70):
                best=None
                for r in np.arange(-180,180,2.5):
                    ax=s5.roll_axis(u,d,r)
                    if ax[2]>=-0.05: continue
                    e=m.evaluate(P,C,port,d,r,pos,nrm)
                    key=(e['V'],e['ctr'],-abs(e['beta']-beta))
                    if best is None or key>best[0]: best=(key,r,e)
                if best and best[0][0]>0:
                    _,r,e=best
                    print('  b%d az%d s%d tipx%.1f C%s d%d r%.0f V%.2f vis%.2f th%.1f depth%.1f'%(
                        beta,az,st,C[0],np.round(C,1),d,r,e['V'],e['visible'],e['theta'] or -1,e['depth']))
