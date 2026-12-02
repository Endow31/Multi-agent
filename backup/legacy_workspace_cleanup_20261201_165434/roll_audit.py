import sys,numpy as np,json
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
C=np.array([151.55,21.96,25.98]); port=np.array(s5.PORTS['U_left'][0]); ax=s5.RigidScope(port,30).axis(C,169.4)
print('axis',ax,'horizon',m.horizon_roll(ax))
print('frame',m.look_at_frame(ax))
r=[x for x in json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))['rows'] if (x['port'],x['delta'],x['kappa'],x['L'])==('U_left',30,1,24)][0]
print('json roll',r['roll'],r['roll_eff'])
