import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
P=s5.mesh(32); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
port=np.array([125.,0,50]); u=s5.access_dir('U_mid',28,180)
s=(t-port)@u; C=port+s*u
for d in (0,30,70):
    print(' delta',d)
    for r in s5.roll_for_downward(u,d):
        ax=s5.roll_axis(u,d,r); g=m.target_geometry(pos,nrm,C,ax)
        print('  r%6.1f ax%s fov%.2f res%.2f z%.1f'%(r,np.round(ax,2),g['fov'].mean(),np.nanmean(g['res']),np.median(g['dist'])))
