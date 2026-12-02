import json, numpy as np, sys, os
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
d=json.load(open('sim/results/e57_v5_nopose_diag.json',encoding='utf-8'))
r=next(x for x in d['rows'] if x['first_missing']=='none')
C=np.array(r['tip'],float); port=np.array(s5.PORTS[r['port']][0],float); P=s5.mesh(r['L'])
pos,nrm,t,n=s5.target_patch(0,0,P,lam=r['kappa'])
print('euclid tip-target',np.linalg.norm(C-t),'Cz',C[2],'L',r['L'])
e=m.evaluate(P,C,port,r['delta'],r['roll'],pos,nrm,kappa=r['kappa'])
print('hard',e['usable_hard'],'V',e['V'],'depth',e['depth'],'ctr',e['ctr'],'inc',e['inc_ok_frac'],'cover',e['cover'],'vis',e['vis_frac'])
print('beta',r['beta'],'clear',m.clearance_along_shaft(P,C,port))