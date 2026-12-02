from pathlib import Path
p = Path("sim/scene_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace("_STATE_CACHE = {}\n", "_STATE_CACHE = {}\n_CLEAR_CACHE = {}\n", 1)
s = s.replace("""    global KAPPA
    KAPPA = float(k)
    _STATE_CACHE.clear()
""", """    global KAPPA
    KAPPA = float(k)
    _STATE_CACHE.clear()
    _CLEAR_CACHE.clear()
""", 1)
s = s.replace("""def rod_clearance(gidx, psi, rho, lateral=0.0, yaw=0.0):
    st = tissue_state(gidx, psi, rho, lateral, yaw)
""", """def rod_clearance(gidx, psi, rho, lateral=0.0, yaw=0.0):
    key = (int(gidx), round(float(psi), 3), round(float(rho), 3),
           round(float(lateral), 3), round(float(yaw), 3))
    got = _CLEAR_CACHE.get(key)
    if got is not None:
        return got
    st = tissue_state(gidx, psi, rho, lateral, yaw)
""", 1)
s = s.replace("""    return float(rs.segment_triangle_distance(P_R, B, tri)) - ROD_R
""", """    got = float(rs.segment_triangle_distance(P_R, B, tri)) - ROD_R
    _CLEAR_CACHE[key] = got
    return got
""", 1)
s = s.replace("""    s_ins = float(np.linalg.norm(np.asarray(C, float) - np.asarray(port, float)))
    return dict(""", """    s_ins = float(np.linalg.norm(np.asarray(C, float) - np.asarray(port, float)))
    clear = clearance_terms(C, port, bed["centre"], gidx, psi, rho, lateral, yaw)
    clear_ok = (clear["rod_tissue"] >= MIN_ROD_TISSUE
                and clear["scope_tissue"] >= MIN_SCOPE_TISSUE
                and (cover <= 0.02 or clear["sight_rod"] >= MIN_SIGHT_ROD))
    hard = bool(hard and clear_ok)
    return dict(""", 1)
s = s.replace("""        psi=float(psi), rho=float(rho), lateral=float(lateral), yaw=float(yaw),
        strain=st, bed=bed)""", """        psi=float(psi), rho=float(rho), lateral=float(lateral), yaw=float(yaw),
        strain=st, bed=bed, clearance=clear, clearance_ok=bool(clear_ok))""", 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
