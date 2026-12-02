import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
T=np.array([38.,0.,-0.6])
Pset=[(135,0,51),(130,0,55),(140,0,60),(135,-30,50),(135,30,50),(150,0,65),(125,0,45)]
print('port | d(axis) | C | shaftlen beta alpha_to_target visible/fov/theta/depth')
for P in Pset:
    P=np.array(P,float)
    for th in (10,20,30,40,50,60): # downward angle from horizontal?
        for az in (-20,0,20):
            # d axis from tip to target: downward with lateral component toward +x? 
            d=np.array([-np.cos(np.deg2rad(th))*np.cos(np.deg2rad(az)),
                        -np.cos(np.deg2rad(th))*np.sin(np.deg2rad(az)),
                        -np.sin(np.deg2rad(th))])
            C=s5.tip_for_dir(P,T,d,30)
            if C is None: continue
            u=(C-P); sl=np.linalg.norm(u); u=u/sl
            beta=np.degrees(np.arcsin(-u[2]))
            if not (5<C[2]<80 and 30<sl<160 and 15<beta<40 and 20<np.linalg.norm(T-C)<150): continue
            ang=np.degrees(np.arccos(np.clip(u@(-d),-1,1)))
            print('P%s d(%d,%d) C%s sl%.0f beta%.1f ang%.1f dep%.0f'%(
                np.round(P,0),th,az,np.round(C,1),sl,beta,ang,np.linalg.norm(T-C)))
