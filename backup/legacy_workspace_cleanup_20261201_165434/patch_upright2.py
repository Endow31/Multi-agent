import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('def upright_roll(')
end=s.index('def target_patch(')
new='''def upright_roll(u, delta_deg, n_scan=721):
    """Roll that makes the image horizon as level as possible.

    delta=0: the optical axis is independent of roll, so the horizon-upright
    roll is closed form (rotate the zero-roll image frame about the optical
    axis until its up-vector is the projected world +z; that angle is zero by
    construction).  delta>0: the axis itself moves with roll; scan the downward
    arc and return the best compromise, which is then reported honestly as a
    residual rather than assumed away.
    """
    u = unit(u); d = np.deg2rad(delta_deg)
    if delta_deg <= 1e-9:
        return 0.0
    ref = np.array([1.0, 0.0, 0.0])
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        w = np.cross(u, np.array([0.0, 0.0, 1.0]))
    w = unit(w); v = np.cross(u, w)
    best = None
    for rr in np.linspace(-180.0, 180.0, n_scan):
        ax = roll_axis(u, delta_deg, rr)
        if ax[2] >= -1e-6:
            continue
        up = np.array([0.0, 0.0, 1.0]) - ax[2] * ax
        if np.linalg.norm(up) < 1e-9:
            up = w
        up = unit(up)
        cam_up = -np.sin(np.deg2rad(rr)) * w + np.cos(np.deg2rad(rr)) * v
        val = float(up @ cam_up)
        if best is None or val > best[0]:
            best = (val, rr)
    return 0.0 if best is None else float(best[1])

'''
s=s[:start]+new+s[end:]
io.open(p,'w',encoding='utf-8').write(s)
print('fast upright roll')
