import sys, numpy as np, json
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
g=json.loads(open('sim/results/e50_v5_grid.json',encoding='utf-8').read())
for port_name,de,k,L in [('L_low',0.0,0.0,20),('L_low',30.0,0.0,20),('L_low',0.0,1.0,20),('U_mid',0.0,1.0,8),('U_mid',0.0,1.0,16),('U_mid',30.0,1.0,20),('U_mid',30.0,0.0,20)]:
    P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=k); port=np.array(s5.PORTS[port_name][0],float); u0=s5.access_dir(port_name)
    b=s5.search_pose(P,port,de,pos,nrm,t,u0,s_range=(60,240),polar_max=45,n_polar=8,n_az=24,n_s=25,down_only=False,beta_range=None,require_hard=False,refine=0,kappa=k)
    print('\n',port_name,de,k,L,'exposed',round(float(s5.separation_mask(P,pos,4.0)[0].mean()),3),'target',np.round(t,1),'normal',np.round(n,2))
    if b is None:
        print('  still no pose even relaxed')
    else:
        C=np.array(b['tip'],float); print('  relaxed V',round(b['V'],3),'theta',round(b['theta'],1),'alpha',round(b['alpha'],1),'beta',round(b['beta'],1),'depth',round(b['depth'],1),'clear',b['clearance'],'tip',np.round(C,1),'hard',b['usable_hard'],'vis',round(b['visible'],2),'cover',round(b['cover'],2))
        cl=m.clearance_along_shaft(P,C,port); print('  clearance',cl,'shaft_z range',round(min(C[2],port[2]),1),round(max(C[2],port[2]),1),'sheet z max',round(float(P.reshape(s5.NX,s5.NY,3)[:,:,2].max()),1))