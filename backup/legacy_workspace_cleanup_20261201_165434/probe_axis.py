import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
T=np.array([38.,0.,-0.6]); P=np.array([135.,0,51])
for C in ([72,-12.4,12.6],[76.5,-14,23],[64.4,-9.6,23],[57.7,0,22.9]):
    C=np.array(C)
    print('\nC',C,'shaft_z',round((C-P)[2]/np.linalg.norm(C-P),2))
    for ang in (30,150):
        pass
    # candidate axis orientation making 30 with shaft: sweep around shaft
    u=(C-P)/np.linalg.norm(C-P)
    for d in (30,):
        for r in np.linspace(-180,180,73):
            ax=s5.roll_axis(u,d,r)
            ang=np.degrees(np.arccos(np.clip(ax@u,-1,1)))
            if ax[2]<-0.05:
                t=T-C; t/=np.linalg.norm(t)
                print('  r%.0f ax%s |ax|? angle_to_shaft %.1f ax_to_target %.2f'%(r,np.round(ax,2),ang,ax@t))
