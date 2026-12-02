import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('def target_patch(')
end=s.index('class material_frame')
new='''def target_patch(dx=0.0, dy=0.0, P=None, lam=1.0, half=6.5, grid_n=7):
    """Two physically distinct ROI boundary cases (kappa = 0 / 1).

    kappa=0 : deep, fixed organ bed.  The ROI normal stays +z and the target
              may translate in-plane with the surgeon's request ``dx,dy``.
    kappa=1 : surface-attached marker.  The ROI is a material point OF the
              retracted sheet, so it inherits the sheet's full translation and
              local normal rotation.  There is no 45 % discount and no locked
              z.

    Intermediate kappa in [0,1] is the stiffness-weighted interpolation
    between those two boundary states (weak fascia spring), which is what a
    real partially attached plaque would do.
    """
    lam = float(np.clip(lam, 0.0, 1.0))
    t_bed = ROI0 + np.array([dx, dy, 0.0])
    n_bed = np.array([0.0, 0.0, 1.0])
    if P is None or lam <= 0.0:
        t, n = t_bed, n_bed
    else:
        mat = material_frame(P, ROI0)
        t_srf = _closest_material_point(P, ROI0)
        n_srf = mat.n
        t = (1.0 - lam) * t_bed + lam * t_srf
        n = unit((1.0 - lam) * n_bed + lam * n_srf)
    a = np.array([1.0, 0.0, 0.0])
    u = unit(a - (a @ n) * n)
    v = np.cross(n, u)
    g = np.linspace(-half, half, int(grid_n))
    gx, gy = np.meshgrid(g, g)
    pos = t + gx.ravel()[:, None] * u + gy.ravel()[:, None] * v
    nrm = np.tile(n, (len(pos), 1))
    return pos, nrm, t, n


def _closest_material_point(P, near):
    """Point on the current sheet carrying the rest-space material ``near``."""
    Q = np.asarray(P, float).reshape(NX, NY, 3)
    # material coordinates are the rest-grid coordinates; evaluate the local
    # frame at the same (i,j) rather than searching in deformed x,y.
    i = int(round(near[0] / LX * (NX - 1)))
    j = int(round((near[1] + HY) / (2.0 * HY) * (NY - 1)))
    i = int(np.clip(i, 0, NX - 1)); j = int(np.clip(j, 0, NY - 1))
    return Q[i, j].copy()


'''
io.open(p,'w',encoding='utf-8').write(s[:start]+new+s[end:])
print('target_patch rewritten')
