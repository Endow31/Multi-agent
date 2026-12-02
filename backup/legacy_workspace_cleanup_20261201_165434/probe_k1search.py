import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
port=np.array(s5.PORTS['U_mid'][0]); u0=s5.access_dir('U_mid')
for L in (24,32,40,44):
    P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=1)
    print('\nL',L,'target',np.round(t,1),'n',np.round(n,2))
    for d in (0,30,70):
        for pol in (22,35,50):
            b=s5.search_pose(P,port,d,pos,nrm,t,u0,polar_max=pol,n_polar=6,n_az=16,n_s=24,s_range=(60,240))
            if b is None:
                print('  d%d pol%d none'%(d,pol)); continue
            print('  d%2d pol%d V%.2f vis%.2f th%.1f dep%.0f beta%.1f s%.0f roll%.0f'%(d,pol,b['V'],b['visible'],b['theta'] or -1,b['depth'],b['beta'],b['s'],b['roll']))
