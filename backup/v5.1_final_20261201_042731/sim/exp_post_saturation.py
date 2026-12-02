"""牵拉饱和后的镜头接管：L 超过 L_crit 后，抬起的组织本身遮挡侧向 ROI。
   比较 固定镜头(在 L=24 中心标定) vs 主动镜头，随 L 与 ROI 侧向偏移变化。
"""
import importlib.util, numpy as np, json, time
spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

ROI0 = np.array([38.0, 0.0, -0.6])
ELEVS = [10,20,30,40,50,60]; RADII = [45,60,75,90,105]; AZIMS = list(range(0,360,30))
LIFTS = [16,24,32,40]
OFFS = [(-15,0),(-10,0),(-5,0),(0,0),(5,0),(10,0),(15,0),(0,-8),(0,8)]
t0=time.time(); meshes={}
for L in LIFTS:
    meshes[L]=m.solve_retraction(m.G0+L*np.array([-np.cos(np.deg2rad(70)),0,np.sin(np.deg2rad(70))]))
    print("mesh",L,f"{time.time()-t0:.0f}s",flush=True)

roi24=m.roi_patch(ROI0,half=6.5,n=7)
Cst=m.usable_at(meshes[24],ROI0,roi24,30,0,75)["camera"]
aim=(ROI0-Cst); aim/=np.linalg.norm(aim)
print("static cam",Cst,flush=True)

def vis_static(L,rc):
    roi=m.roi_patch(rc,half=6.5,n=7); P=meshes[L]
    d=roi-Cst; dist=np.linalg.norm(d,axis=1); dirs=d/dist[:,None]
    fov=(dirs@aim)>np.cos(np.deg2rad(m.FOV_HALF))
    occ=m._ray_hit(Cst, dirs, P[m.TRIS], t_max=dist)|m._capsule_occ(Cst,dirs,m.RET_PIVOT,P[m.GRASP],2.5)
    inc=np.clip(-dirs[:,2],0,1)
    return float((fov&~occ&(inc>m.INC_MIN_COS)).mean())

def vis_active(L,rc):
    roi=m.roi_patch(rc,half=6.5,n=7); P=meshes[L]; best=0.0; bc=None
    for az in AZIMS:
        for el in ELEVS:
            for r in RADII:
                v=m.usable_at(P,rc,roi,el,az,r)
                if not m.camera_feasible(P,v["camera"])["rcm_ok"]: continue
                if v["usable"]>best: best,bc=v["usable"],(el,az,r)
    return best,bc

rows=[]
for L in LIFTS:
    for dx,dy in OFFS:
        rc=ROI0+np.array([dx,dy,0.0])
        s=vis_static(L,rc); a,c=vis_active(L,rc)
        rows.append(dict(L=L,dx=dx,dy=dy,static=s,active=a,cam=c))
        print(f"L{L} ({dx:+d},{dy:+d}) S{s:.2f} A{a:.2f} {c} {time.time()-t0:.0f}s",flush=True)
json.dump(rows,open("sim/results/e16_post_saturation.json","w"),ensure_ascii=False,indent=1)
print()
for L in LIFTS:
    rs=[r for r in rows if r["L"]==L]; s=np.array([r["static"] for r in rs]); a=np.array([r["active"] for r in rs])
    print(f"L{L}: static {s.mean():.3f} succ {(s>=0.9).mean():.2f} | active {a.mean():.3f} succ {(a>=0.9).mean():.2f}")
