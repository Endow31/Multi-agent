import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for name in s5.PORTS: print(name, np.round(s5.PORTS[name][0],1), s5.PORTS[name][1], s5.PORTS[name][2])
