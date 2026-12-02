import sys,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5,metrics_v5 as m
C=np.array([151.55,21.96,25.98]);port=np.array(s5.PORTS['U_left'][0]); ax=s5.RigidScope(port,30).axis(C,169.4)
print('axis',ax)
print('look frame',m.look_at_frame(ax))
print('horizon old',m.horizon_roll(ax,169.4),'inplane',m.inplane_roll(ax,169.4))
print('camera up',m.camera_frame(ax,169.4)[1])
print('world up proj',s5.unit(np.array([0,0,1.])-(np.array([0,0,1.])@ax)*ax))
for r in [0,30,90,169.4]:
 rr,uu=m.camera_frame(ax,r); print(r,'up',np.round(uu,3),'inplane',round(np.degrees(m.inplane_roll(ax,r)),1))
