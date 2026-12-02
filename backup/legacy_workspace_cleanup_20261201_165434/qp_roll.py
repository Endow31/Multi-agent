import sys,numpy as np,json
sys.path.insert(0,'sim')
import scene_v5 as s5,metrics_v5 as m
port=np.array(s5.PORTS['U_mid'][0]);P=s5.mesh(24);pos,nrm,t,n=s5.target_patch(0,0,P,lam=1)
b=s5.search_pose(P,port,30,pos,nrm,t,s5.access_dir('U_mid'),s_range=(60,240),polar_max=30,n_polar=6,n_az=16,n_s=22,require_hard=True)
print('tip',b['tip'],'roll',b['roll'],'V',b['V'],'theta',b['theta'],'ub',b['u'])
# evaluate with roll 0 vs best
for roll in [0,b['roll'],b['roll']+180]:
 e=m.evaluate(P,np.array(b['tip']),port,30,roll,pos,nrm)
 print('roll %.0f V %.2f cov %.2f ctr %.2f th %.1f depth %.0f'%(roll,e['V'],e['cover'],e['ctr'],e['theta'] or -1,e['depth']))
