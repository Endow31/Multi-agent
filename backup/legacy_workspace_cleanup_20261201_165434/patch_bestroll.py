import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''def best_roll(u, delta_deg, C, target):
    """Roll that points the delta-cone axis as close as possible at target."""
    u = unit(u); d = np.deg2rad(delta_deg)
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w = np.cross(u, np.array([0.0, 0.0, 1.0]))
    w = unit(w); v = np.cross(u, w)
    q = np.asarray(target, float) - np.asarray(C, float)
    q = q - (q @ u) * u
    if np.linalg.norm(q) < 1e-8:
        return 0.0
    q = unit(q)
    r = np.rad2deg(np.arctan2(q @ v, q @ w))
    return float(((r + 180.0) % 360.0) - 180.0)
''','''def best_roll(u, delta_deg, C, target=None):
    """Roll that points the delta-cone axis as close as possible at target.

    For delta>0 this is the target-seeking roll.  If ``target`` is None we
    return the horizon-upright roll instead, i.e. the roll whose image up
    vector best matches the projection of world +z.  (v4 searched roll to make
    a steep port "work"; v5 keeps the roll as a real 4th DoF and can choose the
    upright branch because a 20-35 deg flat entry can look down naturally.)
    """
    u = unit(u)
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w = np.cross(u, np.array([0.0, 0.0, 1.0]))
    w = unit(w); v = np.cross(u, w)
    d = np.deg2rad(delta_deg)
    if target is None:
        # axis(r) = cos(d) u + sin(d)(w cos r + v sin r); choose r so the
        # projected world-up is closest to the resulting image-up.  For a
        # shallow flat-entry scope this is the natural "horizon level" roll.
        b0 = np.cos(d) * u + np.sin(d) * w
        # image up for roll r is approximately the component of world up
        # perpendicular to axis; searching the analytic cone is cheap and exact.
        best = None
        for rr in np.linspace(-180.0, 180.0, 721):
            ax = roll_axis(u, delta_deg, rr)
            up = np.array([0.0, 0.0, 1.0]) - ax[2] * ax
            if np.linalg.norm(up) < 1e-9:
                up = b0
            up = unit(up)
            val = float(up @ (np.cos(np.deg2rad(rr)) * w + np.sin(np.deg2rad(rr)) * v))
            if best is None or val > best[0]:
                best = (val, rr)
        return float(best[1])
    q = np.asarray(target, float) - np.asarray(C, float)
    q = q - (q @ u) * u
    if np.linalg.norm(q) < 1e-8:
        return 0.0
    q = unit(q)
    r = np.rad2deg(np.arctan2(q @ v, q @ w))
    return float(((r + 180.0) % 360.0) - 180.0)
''')
io.open(p,'w',encoding='utf-8').write(s)
print('patched best_roll horizon branch')
