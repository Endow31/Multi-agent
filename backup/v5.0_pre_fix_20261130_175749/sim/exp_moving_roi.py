import importlib.util,numpy as np,time,json
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ELEVS=[-20,-10,0,5,10,15,20,25,30,40,50,60,70]; AZIMS=list(range(0,360,30)); RADS=[45,60,75,90,105]
def usable_at(P,roi_c,roi,el,az,r):
    a=np.deg2rad(el); b=np.deg2rad(az)
    v=np.array([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)])
    C=roi_c+r*v
    d=roi-C; dist=np.linalg.norm(d,axis=1); dirs=d/dist[:,None]
    axis=(roi_c-C)/np.linalg.norm(roi_c-C)
    fov=(dirs@axis)>np.cos(np.deg2rad(m.FOV_HALF))
    occ=m._ray_hit(C, dirs, P[m.TRIS], t_max=dist)|m._capsule_occ(C,dirs,m.RET_PIVOT,P[m.GRASP],2.5)
    inc=np.clip(-dirs[:,2],0,1)
    return float((fov&~occ&(inc>m.INC_MIN_COS)).mean())
def camok(P,C):
    return m.camera_feasible(P,C)
res=[]
for L in [0,4,8,12,16,20,24,28,32]:
  for roi_shift in [-12,-6,0,6,12]:
    u=np.array([np.cos(np.deg2rad(70)),0,np.sin(np.deg2rad(70))])
    P=m.solve_retraction(m.G0+L*u); mm=m.metrics_mech(P)
    roi_c=np.array([38.0+roi_shift,0.0,-0.6])
    gx,gy=np.meshgrid(np.linspace(-7,7,7),np.linspace(-7,7,7)); roi=roi_c+np.stack([gx.ravel(),gy.ravel(),0*gx.ravel()],1)
    best=(-1,None)
    for el in ELEVS:
      for az in AZIMS:
        for r in RADS:
          a=np.deg2rad(el); b=np.deg2rad(az)
          C=roi_c+r*np.array([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)])
          ok=camok(P,C)
          if not ok['rcm_ok']: continue
          v=usable_at(P,roi_c,roi,el,az,r)
          if v>best[0]: best=(v,(el,az,r))
    res.append(dict(lift=L,roi_shift=roi_shift,strain=mm['max_strain'],force=mm['force_n'],best_usable=best[0],cam=best[1]))
    print(f'L{L:02d} shift{roi_shift:+03d} st{mm["max_strain"]*100:5.1f}% F{mm["force_n"]:5.2f}N bestUsable{best[0]:.2f} cam{best[1]}')
json.dump(res,open('sim/results/moving_roi.json','w'))
