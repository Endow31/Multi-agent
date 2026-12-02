import sys, json, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, controller_v62 as ctrl
s62.set_kappa(1.0); s62.DELTA=30.0
d=json.load(open('sim/results/e62_v62_trajectory.json',encoding='utf-8'))
port=s62.PORTS[d['port']][0]
for name, rows in d['runs'].items():
    for k in (0, len(rows)//2, len(rows)-1):
        r=rows[k]; x=np.array(r['x'],float); g=int(d['g_nom'] if name!='C_pareto' else d['g_slow'])
        C=np.array(r['tip'],float); T=np.array(r['target'],float)
        try:
            sr=s62.sight_rod_clearance(C,T,g,x[0],x[1],x[2],x[3])
            rs=s62.rod_clearance(g,x[0],x[1],x[2],x[3])
            sc=s62.clearance_along_shaft(C,port,g,x[0],x[1],x[2],x[3])
        except Exception as e:
            sr=rs=sc=float('nan')
        print(name,k,'psi %.1f'%x[0],'sight_rod %.2f rod_tissue %.2f scope_tissue %.2f'%(sr,rs,sc))
