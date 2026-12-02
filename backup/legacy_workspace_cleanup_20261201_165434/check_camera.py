import sys,numpy as np
sys.path.insert(0,'sim'); import scene_v5 as s5, metrics_v5 as m
u=np.array([-.88,0,-.47]); u=s5.unit(u)
for de in [0,30,70]:
 ax=s5.roll_axis(u,de,100)
 print(de,'head0',round(m.inplane_roll(ax,100,camera_roll=0),1),'head=roll',round(m.inplane_roll(ax,100),1),'derot',round(m.derotated_head(ax,100),1),'resid',round(m.inplane_roll(ax,100,camera_roll=m.derotated_head(ax,100)),2))
