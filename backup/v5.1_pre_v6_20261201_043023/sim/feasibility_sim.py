import numpy as np, json, csv, time, os
from scipy.optimize import minimize

# ---------------- geometry / mechanics ----------------
# Draped flap ("gallbladder-like curtain") covering a floor-mounted ROI.
# Fixed at the bed (x=0). Rest shape droops onto the ROI plane (z=ZFLOOR).
LX, HY = 55.0, 28.0
NX, NY = 17, 15
ZFLOOR = -0.6
_i, _j = np.meshgrid(np.arange(NX), np.arange(NY), indexing="ij")
_x = _i.ravel()*LX/(NX-1)
_y = -HY + _j.ravel()*2*HY/(NY-1)
_zs = ZFLOOR + (-ZFLOOR)*(1.0-_x/LX)**2
REST = np.stack([_x, _y, _zs], 1)
def nid(i, j): return i*NY + j
FIXED = np.where(_i.ravel() == 0)[0]
FREE = np.setdiff1d(np.arange(NX*NY), FIXED)
GRASP = nid(NX-1, NY//2)
_edges = []
for i in range(NX):
    for j in range(NY):
        if i+1 < NX: _edges.append((nid(i,j), nid(i+1,j)))
        if j+1 < NY: _edges.append((nid(i,j), nid(i,j+1)))
        if i+1 < NX and j+1 < NY: _edges.append((nid(i,j), nid(i+1,j+1)))
        if i+1 < NX and j-1 >= 0: _edges.append((nid(i,j), nid(i+1,j-1)))
E = np.array(_edges)
L0 = np.linalg.norm(REST[E[:,1]] - REST[E[:,0]], axis=1)
TRIS = []
for i in range(NX-1):
    for j in range(NY-1):
        a,b,c,d = nid(i,j), nid(i+1,j), nid(i+1,j+1), nid(i,j+1)
        TRIS += [(a,b,c), (a,c,d)]
TRIS = np.array(TRIS)
K_EDGE, ALPHA, K_BEND, K_GRASP = 0.25, 8.0, 0.005, 6.7
K_FLOOR = 200.0
THICKNESS = 1.0

def unpack(z):
    P = REST.copy(); P[FREE] = z.reshape(len(FREE), 3); return P

def energy_grad(z, target):
    P = unpack(z)
    A = P[E[:,0]]; B = P[E[:,1]]; d = B-A; l = np.linalg.norm(d, axis=1); s = l/L0 - 1.0
    Et = 0.5*K_EDGE*np.sum(L0**2*(s**2 + ALPHA*s**4))
    coef = K_EDGE*L0*(s + 2*ALPHA*s**3)/np.maximum(l, 1e-9)
    g = np.zeros_like(P); f = coef[:,None]*d
    np.add.at(g, E[:,0], -f); np.add.at(g, E[:,1], f)
    Z = P[:,2].reshape(NX, NY)
    bx = Z[:-2]-2*Z[1:-1]+Z[2:]; by = Z[:,:-2]-2*Z[:,1:-1]+Z[:,2:]
    Et += 0.5*K_BEND*((bx**2).sum() + (by**2).sum())
    gz = np.zeros((NX, NY))
    gz[:-2] += K_BEND*bx; gz[1:-1] += -2*K_BEND*bx; gz[2:] += K_BEND*bx
    gz[:,:-2] += K_BEND*by; gz[:,1:-1] += -2*K_BEND*by; gz[:,2:] += K_BEND*by
    g[:,2] += gz.ravel()
    diff = P[GRASP]-target
    Et += 0.5*K_GRASP*diff@diff; g[GRASP] += K_GRASP*diff
    below = np.maximum(0.0, (ZFLOOR - 0.2) - P[:,2])
    Et += 0.5*K_FLOOR*(below**2).sum(); g[:,2] += -K_FLOOR*below
    return float(Et), g[FREE].ravel()

class _Obj:
    def __init__(self, t): self.t = np.asarray(t, float); self.c = None
    def _e(self, z):
        if self.c is None or not np.array_equal(self.c[0], z):
            self.c = (z.copy(), energy_grad(z, self.t))
        return self.c[1]
    def __call__(self, z): return self._e(z)[0]
    def jac(self, z): return self._e(z)[1]

BASE_Z = REST[FREE].ravel()
P0 = unpack(BASE_Z)
G0 = P0[GRASP].copy()

def solve_retraction(target, steps=14):
    z = BASE_Z.copy()
    for k in range(1, steps+1):
        t = G0 + (target-G0)*k/steps
        o = _Obj(t)
        r = minimize(o, z, jac=o.jac, method="L-BFGS-B",
                     options={"maxiter": 1500, "maxfun": 150000})
        z = r.x
    return unpack(z)

def metrics_mech(P):
    l = np.linalg.norm(P[E[:,1]]-P[E[:,0]], axis=1)
    st = l/L0 - 1.0
    A = P[E[:,0]]; B = P[E[:,1]]; d = B-A; ln = np.linalg.norm(d, axis=1); s = ln/L0-1.0
    coef = K_EDGE*L0*(s + 2*ALPHA*s**3)/np.maximum(ln, 1e-9); f = coef[:,None]*d
    mask = (E[:,0] == GRASP) | (E[:,1] == GRASP)
    edge_w = 2.0*HY/(NY-1)
    force = float(np.linalg.norm(f[mask].sum(0))*edge_w*THICKNESS)
    area = 0.5*np.linalg.norm(np.cross(P[TRIS[:,1]]-P[TRIS[:,0]],
                                       P[TRIS[:,2]]-P[TRIS[:,0]]), axis=1).sum()
    area0 = 0.5*np.linalg.norm(np.cross(REST[TRIS[:,1]]-REST[TRIS[:,0]],
                                        REST[TRIS[:,2]]-REST[TRIS[:,0]]), axis=1).sum()
    stretch_15 = float((st > 0.15).mean())
    return dict(max_strain=float(st.max()), p95_strain=float(np.percentile(st,95)),
                force_n=force, area_ratio=float(area/area0),
                frac_over_15pct=stretch_15,
                exposed_area=float((P[:,2] > (ZFLOOR+2.0)).mean()),
                grasp_z=float(P[GRASP,2]), grasp=np.round(P[GRASP], 3).tolist())

# ---------------- camera / visibility ----------------
ROI_C = np.array([38.0, 0.0, -0.6])
_gx, _gy = np.meshgrid(np.linspace(-8,8,9), np.linspace(-8,8,9))
ROI = ROI_C + np.stack([_gx.ravel(), _gy.ravel(), np.zeros(_gx.size)], 1)
ROI_N = np.tile(np.array([0.,0.,1.]), (len(ROI),1))
CAM_PIVOT = np.array([92.0, -58.0, -2.0])
RET_PIVOT = np.array([104.0, 62.0, 34.0])
FOV_HALF = 37.5
INC_MIN_COS = np.cos(np.deg2rad(65.0))
D_MIN, D_MAX = 25.0, 160.0

def _ray_hit(orig, dirs, tp, eps=1e-9, t_max=None):
    """Does each ray hit any triangle inside [0, t_max]?

    t_max is the distance to the ROI point plus THICKNESS. Without an upper
    bound the test also counts triangles *behind* the target, which is wrong:
    the flap drapes onto the target plane and sags a fraction of a millimetre
    below it, so an unbounded test reports the target as occluded by the sheet
    it is painted on. The tolerance is one tissue thickness because a sheet
    within one thickness of the target is in contact with it.
    """
    v0 = tp[:,0]; e1 = tp[:,1]-v0; e2 = tp[:,2]-v0
    p = np.cross(dirs[:,None,:], e2[None,:,:]); det = (e1[None,:,:]*p).sum(-1)
    ok = np.abs(det) > eps
    inv = np.where(ok, 1.0/np.where(ok, det, 1.0), 0.0)
    tv = orig[None,None,:]-v0[None,:,:]
    u = (tv*p).sum(-1)*inv
    q = np.cross(tv, e1[None,:,:])
    v = (dirs[:,None,:]*q).sum(-1)*inv
    t = (e2[None,:,:]*q).sum(-1)*inv
    hit = ok & (u >= -1e-7) & (v >= -1e-7) & (u+v <= 1+1e-7) & (t > 1e-6)
    if t_max is not None:
        hit = hit & (t <= np.asarray(t_max).reshape(-1, 1) + THICKNESS)
    return hit.any(1)

def _capsule_occ(orig, dirs, a, b, r):
    ab = b-a; w = orig-a
    A11, A12, A22 = 1.0, float(dirs.mean(0)@ab), float(ab@ab)
    det = A11*A22 - A12*A12
    if abs(det) < 1e-12: return np.zeros(len(dirs), bool)
    b1 = dirs@w; b2 = dirs@ab
    t = np.maximum((b2*A12 - b1*A22)/det, 0.0)
    s = np.clip((b1*A11 - b2*A12)/det, 0, 1)
    Pq = orig + t[:,None]*dirs
    Q = a + s[:,None]*ab
    return np.linalg.norm(Pq-Q, axis=1) < r

def _seg_tri_hit(p0, p1, tp):
    d = p1-p0; L = np.linalg.norm(d)
    if L < 1e-9: return False
    return bool(_ray_hit(p0, (d/L)[None,:], tp, t_max=np.array([L])).any())

def _seg_tri_dist(p0, p1, tp):
    # min distance between segment and each triangle, approximate by sampling
    s = np.linspace(0,1,13)[:,None,None]
    pts = p0 + s*(p1-p0)
    # point-to-triangle distance (clamped barycentric)
    v0 = tp[None,:,0]; e1 = tp[None,:,1]-v0; e2 = tp[None,:,2]-v0
    d = pts - v0
    a = (e1*e1).sum(-1); b = (e1*e2).sum(-1); c = (e2*e2).sum(-1)
    dd = (e1*d).sum(-1); e = (e2*d).sum(-1)
    det = a*c-b*b
    s1 = np.where(np.abs(det)>1e-12, (b*e-c*dd)/np.where(np.abs(det)>1e-12,det,1), 0)
    t1 = np.where(np.abs(det)>1e-12, (a*e-b*dd)/np.where(np.abs(det)>1e-12,det,1), 0)
    s1 = np.clip(s1,0,1); t1 = np.clip(t1,0,1)
    proj = v0 + s1[...,None]*e1 + t1[...,None]*e2
    return float(np.linalg.norm(pts-proj,axis=-1).min())

def _seg_seg_dist(p0, p1, a, b):
    d1 = p1-p0; d2 = b-a; r = p0-a
    a11 = d1@d1; a22 = d2@d2; a12 = d1@d2; b1 = d1@r; b2 = d2@r
    den = a11*a22 - a12*a12
    if den < 1e-12:
        s = 0.0; t = np.clip(b2/a22, 0, 1)
    else:
        s = np.clip((a12*b2 - a22*b1)/den, 0, 1)
        t = np.clip((a11*b2 - a12*b1)/den, 0, 1)
    return float(np.linalg.norm((p0+s*d1)-(a+t*d2)))

def viewpoint_position(elev_deg, azim_deg, radius):
    el = np.deg2rad(elev_deg); az = np.deg2rad(azim_deg)
    v = np.array([np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)])
    return ROI_C + radius*v, v

def evaluate_view(P, C):
    tp = P[TRIS]; gp = P[GRASP]
    d = ROI - C; dist = np.linalg.norm(d, axis=1); dirs = d/dist[:,None]
    axis = (ROI_C - C); axis = axis/np.linalg.norm(axis)
    infov = (dirs@axis) > np.cos(np.deg2rad(FOV_HALF))
    occ_t = _ray_hit(C, dirs, tp, t_max=dist)
    occ_s = _capsule_occ(C, dirs, RET_PIVOT, gp, 2.5)
    occ = occ_t | occ_s
    vis = float((infov & ~occ).mean())
    inc = np.clip((-dirs*ROI_N).sum(1), 0, 1)
    inc_ok = inc > INC_MIN_COS
    usable = float((infov & ~occ & inc_ok).mean())
    axis_cross = (dirs@axis)
    central = axis_cross > np.cos(np.deg2rad(0.6*FOV_HALF))
    centering = float((central & ~occ).mean())
    depth = float(np.linalg.norm(ROI_C-C))
    g_inc = float(np.clip((inc.mean()-np.cos(np.deg2rad(70)))/(np.cos(np.deg2rad(25))-np.cos(np.deg2rad(70))),0,1))
    g_dist = float(np.exp(-0.5*((depth-75.0)/30.0)**2))
    quality = float(usable*centering*g_inc*g_dist)
    return dict(visible=vis, occluded=float(occ.mean()), incidence=float(inc.mean()),
                usable=usable, centering=centering, fov=float(infov.mean()),
                depth=depth, quality=quality)

def camera_feasible(P, C):
    tp = P[TRIS]; gp = P[GRASP]
    shaft_len = float(np.linalg.norm(C-CAM_PIVOT))
    shaft_clear = _seg_tri_dist(CAM_PIVOT, C, tp) > 3.0
    ret_clear = _seg_seg_dist(CAM_PIVOT, C, RET_PIVOT, gp) > 8.0
    return dict(shaft_clear=bool(shaft_clear), ret_clear=bool(ret_clear),
                above_floor=bool(C[2] > 5.0), depth_ok=bool(D_MIN <= shaft_len <= D_MAX),
                shaft_len=shaft_len,
                rcm_ok=bool(shaft_clear and ret_clear and C[2] > 5.0 and D_MIN <= shaft_len <= D_MAX))

# ---------------- experiment grids ----------------
LIFTS   = [0,4,8,12,16,20,24,28,32]
PHIS    = [150,180,210]
THETAS  = [55,70,85]
ELEVS   = [-20,-10,0,5,10,15,20,25,30,40,50,60,70]
AZIMS   = list(range(0,360,30))
RADII   = [45,60,75,90,105]
ROI_SHIFTS = [-12,-6,0,6,12]
RET_DIR = dict(theta=70.0, phi=180.0)

def retract(L, theta=70.0, phi=180.0):
    u = np.array([np.cos(np.deg2rad(theta))*np.cos(np.deg2rad(phi)),
                  np.cos(np.deg2rad(theta))*np.sin(np.deg2rad(phi)),
                  np.sin(np.deg2rad(theta))])
    return solve_retraction(G0 + L*u)

def roi_patch(roi_c, half=7.0, n=7):
    gx, gy = np.meshgrid(np.linspace(-half,half,n), np.linspace(-half,half,n))
    return roi_c + np.stack([gx.ravel(), gy.ravel(), np.zeros(gx.size)], 1)

def usable_at(P, roi_c, roi, elev, azim, radius, aim=None):
    """aim=None -> camera is actively aimed at roi_c (pan/tilt)
       aim=vector -> fixed optical axis (a truly static camera)"""
    el = np.deg2rad(elev); az = np.deg2rad(azim)
    v = np.array([np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)])
    C = roi_c + radius*v
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d/dist[:,None]
    axis = (roi_c-C)/np.linalg.norm(roi_c-C) if aim is None else np.asarray(aim, float)
    fov = (dirs@axis) > np.cos(np.deg2rad(FOV_HALF))
    occ = _ray_hit(C, dirs, P[TRIS], t_max=dist) | _capsule_occ(C, dirs, RET_PIVOT, P[GRASP], 2.5)
    inc = np.clip(-dirs[:,2], 0, 1)
    vis = fov & ~occ
    usable = vis & (inc > INC_MIN_COS)
    cent = vis & ((dirs@axis) > np.cos(np.deg2rad(FOV_HALF/2)))
    return dict(visible=float(vis.mean()), usable=float(usable.mean()),
                centered=float(cent.mean()), incidence=float(inc.mean()),
                occluded=float(occ.mean()), depth=float(np.linalg.norm(roi_c-C)),
                camera=C, pos=(elev,azim,radius))

def grid_scan(P, roi_c, roi):
    out = []
    for el in ELEVS:
        for az in AZIMS:
            for r in RADII:
                v = usable_at(P, roi_c, roi, el, az, r)
                C = v["camera"]
                cv = camera_feasible(P, C)
                out.append(dict(elev=el, azim=az, radius=r,
                                visible=v["visible"], usable=v["usable"],
                                centered=v["centered"], incidence=v["incidence"],
                                occluded=v["occluded"], depth=v["depth"],
                                **{k:cv[k] for k in ["shaft_clear","ret_clear","above_floor","depth_ok","rcm_ok"]}))
    return out

def best_view(P, roi_c, roi, require_rcm=True):
    best = None
    for el in ELEVS:
        for az in AZIMS:
            for r in RADII:
                v = usable_at(P, roi_c, roi, el, az, r)
                if require_rcm and not camera_feasible(P, v["camera"])["rcm_ok"]:
                    continue
                if best is None or (v["usable"], v["centered"]) > (best["usable"], best["centered"]):
                    best = dict(v)
    return best

if __name__ == "__main__":
    import os, time, csv, json
    os.makedirs("sim/results", exist_ok=True)
    t0 = time.time()

    # E1: retraction continuum + camera sweep, single fixed ROI
    roi_c = ROI_C.copy(); roi = roi_patch(roi_c)
    e1 = []
    for L in LIFTS:
        P = retract(L); mm = metrics_mech(P)
        for row in grid_scan(P, roi_c, roi):
            row.update(lift=L, **{k:mm[k] for k in ["max_strain","p95_strain","force_n","area_ratio","exposed_area"]})
            row["grasp"] = mm["grasp"]
            e1.append(row)
    with open("sim/results/e1_single_roi.json","w",encoding="utf-8") as f: json.dump(e1,f)

    # E2: moving ROI (lesion / target migrates along the organ)
    e2 = []
    for L in LIFTS:
        P = retract(L); mm = metrics_mech(P)
        for sh in ROI_SHIFTS:
            rc = roi_c + np.array([sh,0,0]); rp = roi_patch(rc)
            b = best_view(P, rc, rp)
            e2.append(dict(lift=L, roi_shift=sh, strain=mm["max_strain"],
                           force=mm["force_n"], usable=b["usable"],
                           visible=b["visible"], centered=b["centered"],
                           elev=b["pos"][0], azim=b["pos"][1], radius=b["pos"][2]))
    with open("sim/results/e2_moving_roi.json","w",encoding="utf-8") as f: json.dump(e2,f)

    # E3: retraction direction sweep at fixed lift, camera re-optimized
    e3 = []
    for th in THETAS:
        for ph in PHIS:
            for L in [0,8,16,24,32]:
                P = retract(L, th, ph); mm = metrics_mech(P)
                b = best_view(P, roi_c, roi)
                e3.append(dict(theta=th, phi=ph, lift=L, strain=mm["max_strain"],
                               force=mm["force_n"], area_ratio=mm["area_ratio"],
                               usable=b["usable"] if b else 0.0,
                               centered=b["centered"] if b else 0.0,
                               elev=b["pos"][0] if b else None,
                               azim=b["pos"][1] if b else None,
                               rcm=b["pos"] is not None))
    with open("sim/results/e3_directions.json","w",encoding="utf-8") as f: json.dump(e3,f)

    print("done in %.1fs" % (time.time()-t0))
