import sys,json,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5
# sample best rows with geometry
d=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for key in [('U_mid',30,1,24),('U_left',0,1,24),('U_left',30,1,24),('L_low',30,1,24),('U_mid',0,0,24)]:
 r=[r for r in d['rows'] if (r['port'],r['delta'],r['kappa'],r['L'])==key][0]
 print('\n',key,'beta',r['beta'],'V',r['V'],'ctr',r['ctr'],'vis',r['visible'],'theta',r['theta'],'depth',r['depth'],'roll',r['roll'],'tip',r['tip'],'axis',r['axis'])
 P=s5.mesh(key[3]); pos,nrm,t,n=s5.target_patch(0,0,P,lam=key[2]);
 print('t',t,'n',n,'normal centroid',nrm.mean(0))
