import numpy as np, sys, json
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
for k in [0,1]:
 P=s5.mesh(24); pos,nrm,t,n=s5.target_patch(0,0,P,lam=k)
 print('k',k,'t',t,'n',n)
 # old best U_left d30
 r=[x for x in json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))['rows'] if (x['port'],x['delta'],x['kappa'],x['L'])==('U_left',30,1,24)][0]
 C=np.array(r['tip']); ax=np.array(r['axis'])
 g=m.target_geometry(pos,nrm,C,ax)
 print('theta',np.round(np.percentile(g['theta'],[0,25,50,75,100]),1),'incfrac',g['inc_ok'].mean())
 # with flipped normal
 gn=m.target_geometry(pos,-nrm,C,ax)
 print('flipped theta',np.round(np.percentile(gn['theta'],[0,25,50,75,100]),1),'incfrac',gn['inc_ok'].mean())
