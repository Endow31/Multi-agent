import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('def surrogate(')
end=s.index('def project_safe(')
new='''def _soft_geometry(pos, nrm, C, axis):
    """Per-point FOV/incidence geometry that stays finite outside the FOV.

    Hard visibility is a step and therefore useless for finite differences.
    Here every ROI point gets a continuous radial image coordinate and a
    continuous incidence angle, which lets the QP see which way the target is
    leaving the frame.
    """
    pos = np.asarray(pos, float); nrm = np.asarray(nrm, float)
    axis = s5.unit(axis)
    right, up = m.look_at_frame(axis)
    d = pos - C
    rng = np.linalg.norm(d, axis=1)
    dirs = d / np.maximum(rng[:, None], 1e-12)
    z = d @ axis
    # points behind the camera are strongly penalised but finite
    safe_z = np.maximum(z, 1.0)
    xr = d @ right; xu = d @ up
    res = np.sqrt(xr ** 2 + xu ** 2) / safe_z / np.tan(np.deg2rad(s5.FOV_HALF))
    res = np.where(z > 1.0, res, 20.0 + (-z) / 5.0)
    inc = np.clip(((-dirs) * nrm).sum(1), -1.0, 1.0)
    theta = np.degrees(np.arccos(inc))
    return res, theta, z


def surrogate(e):
    """Smooth proxy of usable exposure (finite even when the ROI is off-screen)."""
    if e is None or e.get("_raw") is None:
        return 0.0
    pos, nrm, C, axis = e["_raw"]
    res, theta, z = _soft_geometry(pos, nrm, C, axis)
    soft_fov = 1.0 / (1.0 + np.exp((res - 0.85) / 0.12))
    soft_ctr = np.clip(1.0 - (res / m.MARGIN) ** 2, 0.0, 1.0)
    soft_inc = 1.0 / (1.0 + np.exp((theta - 58.0) / 4.0))
    q = float(np.mean(soft_fov * soft_ctr * soft_inc))
    so = float(e.get("standoff", 0.0) or 0.0)
    return q * so


'''
s=s[:start]+new+s[end:]
# attach raw geometry in evaluate_x
s=s.replace('''    e = m.evaluate(P, C, port, DELTA, roll, pos, nrm)
    e["clearance"] = cl''','''    e = m.evaluate(P, C, port, DELTA, roll, pos, nrm)
    e["_raw"] = (pos, nrm, C, ax)
    e["clearance"] = cl''')
s=s.replace('''    print('    dbg g=', np.round(g, 5), 'f0=', round(f0, 3))\n''','')
io.open(p,'w',encoding='utf-8').write(s)
print('soft surrogate installed')
