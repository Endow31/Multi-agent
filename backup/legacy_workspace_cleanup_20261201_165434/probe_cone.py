import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for name in s5.PORTS:
    u=s5.access_dir(name)
    print(name,'u',np.round(u,3),'uz',round(u[2],3))
    ref=np.array([1.,0,0]); w=ref-(ref@u)*u; w/=np.linalg.norm(w); v=np.cross(u,w)
    print('  w',np.round(w,3),'v',np.round(v,3))
    for d in (0,30,70):
        b0=np.cos(np.deg2rad(d))*u+np.sin(np.deg2rad(d))*w
        print('   d',d,'min z',round(b0[2]-np.sin(np.deg2rad(d)),3),'max z',round(b0[2]+np.sin(np.deg2rad(d)),3))
