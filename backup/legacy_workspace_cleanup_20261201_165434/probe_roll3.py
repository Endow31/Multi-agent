import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for name in s5.PORTS:
    u=s5.access_dir(name)
    for d in (0,30,70):
        rs=s5.roll_for_downward(u,d)
        print(name,d,len(rs), None if not rs else (round(rs[0],1),round(rs[-1],1)))
