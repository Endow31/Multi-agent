"""2x2 因子实验：{牵拉 L=16, L=22} x {固定镜头, 主动镜头}，同一目标迁移轨迹 + 器械方位占用带。"""
import importlib.util, numpy as np, json, time
spec = importlib.util.spec_from_file_location("fs", "sim/feasibility_sim.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

ELEVS=[10,20,30,40,50]; RADII=[55,75,95]; AZIMS=list(range(-180,180,15))
_t0=time.time(); _mesh={}
def mesh(L):
    if L not in _mesh:
        _mesh[L]=m.solve_retraction(m.G0+L*np.array([-np.cos(np.deg2rad(70)),0,np.sin(np.deg2rad(70))]))
    return _mesh[L]
_mech={}
def mech(L):
    if L not in _mech: _mech[L]=m.metrics_mech(mesh(L))
    return _mech[L]

def vis_static(L, roi_c, C, aim):
    roi=m.roi_patch(roi_c,half=6.5,n=7); P=mesh(L)
    d=roi-C; dist=np.linalg.norm(d,axis=1); dirs=d/dist[:,None]
    fov=(dirs@aim)>np.cos(np.deg2rad(m.FOV_HALF))
    occ=m._ray_hit(C, dirs, P[m.TRIS], t_max=dist)|m._capsule_occ(C,dirs,m.RET_PIVOT,P[m.GRASP],2.5)
    inc=np.clip(-dirs[:,2],0,1)
    return float((fov&~occ&(inc>m.INC_MIN_COS)).mean())

_cache={}
def vis_active(L, roi_c, band):
    key=(L, round(roi_c[0],3), round(roi_c[1],3), round(band,3))
    if key in _cache: return _cache[key]
    P=mesh(L); roi=m.roi_patch(roi_c,half=6.5,n=7); best=0.0; bc=None
    for az in AZIMS:
        if abs(az-band)<12: continue
        for el in ELEVS:
            for r in RADII:
                v=m.usable_at(P,roi_c,roi,el,az,r)
                if not m.camera_feasible(P,v["camera"])["rcm_ok"]: continue
                if v["usable"]>best: best,bc=v["usable"],(el,az,r)
    _cache[key]=(best,bc); return _cache[key]

T=24
path=[np.array([30.0+16.0*t/(T-1), -14.0+28.0*t/(T-1), -0.6]) for t in range(T)]
roi0=m.roi_patch(path[0],half=6.5,n=7)
Cst=m.usable_at(mesh(16),path[0],roi0,30,0,75)["camera"]
aim=(path[0]-Cst); aim/=np.linalg.norm(aim)
rows=[]
for t,rc in enumerate(path):
    band=-30.0+60.0*t/(T-1)
    r16s=vis_static(16,rc,Cst,aim)
    r22s=vis_static(22,rc,Cst,aim)
    r16a,c16=vis_active(16,rc,band)
    r22a,c22=vis_active(22,rc,band)
    rows.append(dict(t=t,roi=rc.tolist(),band=band,
        s16=r16s,s22=r22s,a16=r16a,a22=r22a,c16=c16,c22=c22))
    print(f"t{t:02d} stat16={r16s:.2f} stat22={r22s:.2f} act16={r16a:.2f} act22={r22a:.2f}  t={time.time()-_t0:.0f}s",flush=True)
json.dump(rows,open("sim/results/e13_factorial.json","w"),ensure_ascii=False,indent=1)
print()
for k in ["s16","s22","a16","a22"]:
    v=np.array([r[k] for r in rows])
    print(k,"mean",round(float(v.mean()),3),"succ(>=0.9)",round(float((v>=0.9).mean()),3))
print("strain16 %.2f%%  strain22 %.2f%%"% (100*mech(16)["max_strain"],100*mech(22)["max_strain"]))
print("force16 %.3fN  force22 %.3fN"% (mech(16)["force_n"],mech(22)["force_n"]))
