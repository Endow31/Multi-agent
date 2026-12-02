import json, numpy as np, sys
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
d=json.load(open('sim/results/e57_v5_nopose_diag.json',encoding='utf-8'))
port_name='U_left'; port=np.array(s5.PORTS[port_name][0],float)
P=s5.mesh(20); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0.0)
u0=s5.access_dir(port_name)
b=s5.search_pose(P,port,70.0,pos,nrm,t,u0,s_range=(60,240),polar_max=30,n_polar=6,n_az=16,n_s=22,require_hard=False,kappa=0.0)
print('default',None if b is None else (b['V'],b['usable_hard'],b['beta'],b['depth']))
for br in [(0,90),(5,40),(8,40),(10,40),(11,40),(12,40)]:
    b=s5.search_pose(P,port,70.0,pos,nrm,t,u0,s_range=(60,240),polar_max=30,n_polar=6,n_az=16,n_s=22,require_hard=False,kappa=0.0,beta_range=br)
    print(br,None if b is None else (round(b['V'],3),b['usable_hard'],round(b['beta'],1),round(b['depth'],1)))