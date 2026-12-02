import sys, time, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
t0=time.time()
for name in ('U_mid','L_low'):
    port=np.array(s5.PORTS[name][0]); u0=s5.access_dir(name)
    for L in (24,32,40):
        P=s5.mesh(L)
        for lam in (0,1):
            pos,nrm,t,n=s5.target_patch(0,0,P,lam=lam)
            row=[]
            for d in (0,30,70):
                b=s5.search_pose(P,port,d,pos,nrm,t,u0,polar_max=22,n_polar=5,n_az=12,n_s=18)
                row.append('d%d:%s'%(d,'none' if b is None else 'V%.2f vis%.2f th%.0f dep%.0f b%.0f s%.0f'%(b['V'],b['visible'],b['theta'] or -1,b['depth'],b['beta'],b['s'])))
            print(name,'L%d lam%d'%(L,lam),' | '.join(row), '%.1fs'%(time.time()-t0),flush=True)
