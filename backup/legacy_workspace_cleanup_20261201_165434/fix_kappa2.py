import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('def target_patch(')
end=s.index('class material_frame')
new='''def target_patch(dx=0.0, dy=0.0, P=None, lam=1.0, half=6.5, grid_n=7,
                 standoff=3.0):
    """Two boundary conditions for the ROI (kappa = 0 / 1).

    kappa=0 : deep fixed bed.  Normal +z, target translates in-plane by the
              surgeon's requested (dx,dy), z not pinned.
    kappa=1 : surface-attached marker.  The ROI is a material point of the
              retracted sheet; it inherits the sheet's translation and normal,
              and is lifted off the sheet by a small standoff so it is a
              visible plaque on the surface rather than a point buried in the
              membrane.  No 45%% discount and no locked z: a marker on a steep
              sheet is kept as a genuine failure boundary condition.
    Intermediate kappa interpolates between the two states.
    """
    lam = float(np.clip(lam, 0.0, 1.0))
    t_bed = ROI0 + np.array([dx, dy, 0.0])
    n_bed = np.array([0.0, 0.0, 1.0])
    if P is None or lam <= 0.0:
        t, n = t_bed, n_bed
    else:
        mat = material_frame(P, ROI0)
        t_srf = _closest_material_point(P, ROI0) + float(standoff) * mat.n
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


'''
io.open(p,'w',encoding='utf-8').write(s[:start]+new+s[end:])
print('kappa boundary rewritten')
