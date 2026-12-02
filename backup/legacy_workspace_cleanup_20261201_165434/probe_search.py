import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for name in ('U_mid','U_right','L_low'):
    port=np.array(s5.PORTS[name][0]); u0=s5.access_dir(name)
    for L in (24,28,32,36,40,44):
        P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
        print('\n%s L%d'%(name,L))
        for d in (0,30,70):
            b=s5.search_pose(P,port,d,pos,nrm,t,u0)
            if b is None: print('  d%d none'%d); continue
            print('  d%2d V%.2f vis%.2f th%.1f dep%.0f s%.0f beta%.1f roll%.0f ctr%.2f'%(d,b['V'],b['visible'],b['theta'] or -1,b['depth'],b['s'],b['beta'],b['roll'],b['ctr']))
