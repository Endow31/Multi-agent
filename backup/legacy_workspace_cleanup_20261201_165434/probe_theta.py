import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
P=s5.mesh(36); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
print('ROI',t,'n',n)
for name in s5.PORTS:
    port=np.array(s5.PORTS[name][0]); u0=s5.access_dir(name)
    print('\n',name,'port',np.round(port,0))
    for polar in (0,20,32):
        b=s5.search_pose(P,port,0,pos,nrm,t,u0,polar_max=polar)
        print(' polar',polar,'none' if b is None else 'V%.2f vis%.2f th%.1f beta%.1f s%.0f dep%.0f'%(b['V'],b['visible'],b['theta'] or -1,b['beta'],b['s'],b['depth']))
    # direct with C at several heights
    for C in (np.array([90,0,20]),np.array([100,0,30]),np.array([110,0,40]),np.array([70,0,15])):
        for r in (0,):
            e=m.evaluate(P,C,port,0,r,pos,nrm)
            print('  C%s V%.2f vis%.2f th%.1f dep%.0f'%(C,e['V'],e['visible'],e['theta'] or -1,e['depth']))
