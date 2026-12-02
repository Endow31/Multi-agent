import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
insert='''
def upright_roll(u, delta_deg, n_scan=721):
    """Roll that makes the image horizon as level as possible.

    For a 0-deg scope the optical axis is independent of roll, so this is a
    closed-form choice.  For a beveled scope the axis moves with roll, and an
    upright image may not be compatible with looking down at the ROI; we return
    the best roll on the downward arc and let the caller report the residual.
    """
    u = unit(u); d = np.deg2rad(delta_deg)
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
        # camera up for this roll: -sin(r) w + cos(r) v
        cam_up = -np.sin(np.deg2rad(rr)) * w + np.cos(np.deg2rad(rr)) * v
        val = float(up @ cam_up)
        if best is None or val > best[0]:
            best = (val, rr)
    return 0.0 if best is None else float(best[1])

'''
s=s.replace('''def target_patch(dx=0.0, dy=0.0, P=None, lam=1.0, half=6.5, grid_n=7,''',insert+'''def target_patch(dx=0.0, dy=0.0, P=None, lam=1.0, half=6.5, grid_n=7,''')
s=s.replace('''            r = best_roll(u, delta, C, target)
            ax = roll_axis(u, delta, r)''','''            r = upright_roll(u, delta) if delta <= 1e-9 else best_roll(u, delta, C, target)
            ax = roll_axis(u, delta, r)''')
io.open(p,'w',encoding='utf-8').write(s)
print('upright_roll added and used for delta=0')
