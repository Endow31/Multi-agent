import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for name in s5.PORTS:
    u=s5.access_dir(name)
    for d in (0,30,70):
        r=s5.roll_for_downward(u,d,target=np.array([1,0,-0.3]))
        print(name,d,'n',len(r),'first',None if not r else round(r[0],1),'z',None if not r else round(s5.roll_axis(u,d,r[0])[2],3))
