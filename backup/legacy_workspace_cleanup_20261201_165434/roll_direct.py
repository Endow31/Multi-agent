import json, numpy as np, sys
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for de in [0,30,70]:
 for r in [q for q in g['rows'] if q['delta']==de and q['port']=='U_mid' and q['kappa']==0 and q['L']==24]:
  print('delta',de,'roll',r['roll'],'tip',r['tip'],'axis',r['axis'])
  u=s5.unit(np.array(r['tip'])-np.array(s5.PORTS['U_mid'][0]))
  ax=s5.roll_axis(u,de,r['roll'])
  print(' inplane',np.degrees(m.inplane_roll(ax,r['roll'])),'horizon',np.degrees(m.horizon_roll(ax,r['roll'])))
  print(' up vec check')
  right,up=m.look_at_frame(ax); p=np.array([0.,0.,1.])-ax[2]*ax; p=s5.unit(p)
  print(' p dot up',p@up,'dot right',p@right,'n',ax)
