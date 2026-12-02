from pathlib import Path
p = Path('sim/scene_v5.py')
s = p.read_text(encoding='utf-8')
start = s.index('def target_patch(')
end = s.index('class material_frame')
new = '''def target_patch(dx=0.0, dy=0.0, P=None, lam=1.0, half=6.5, grid_n=7,
                 iters=60):
    """Elastic ROI coupling with a prestrain: kappa in [0, 1].

    The ROI is a patch of the same tissue as the flap.  Its material point is
    tied to the bed by a weak fascia spring (stiffness k_bed) and to the moving
    flap by the tissue itself (k_tissue).  In equilibrium the displacement is
    the stiffness-weighted mean of the two:

        x = (1-kappa)*x_bed + kappa*S(x0),   kappa = k_bed/(k_bed+k_tissue)

    with x_bed = ROI0 + (dx, dy, 0) the prescribed in-plane bed offset and
    S(x0) the material map of the *rest* ROI point.  Nothing is pinned to
    z=-0.6 and no component is scaled by 45%.  kappa=0 is the fixed-bed case
    and kappa=1 the fully tissue-borne case.  Because S(x0) is evaluated at
    the rest point, the map does not fold back on itself (the previous draft
    evaluated S at the moving point and inflated z to 8.5 mm at L=28).
    """
    lam = float(np.clip(lam, 0.0, 1.0))
    x_bed = ROI0 + np.array([dx, dy, 0.0])
    if P is None or lam <= 0.0:
        t = x_bed.copy()
        n = np.array([0.0, 0.0, 1.0])
    else:
        mat = material_frame(P, ROI0)
        S, n_flap = mat.apply(ROI0)
        t = (1.0 - lam) * x_bed + lam * S
        n = unit((1.0 - lam) * np.array([0.0, 0.0, 1.0]) + lam * n_flap)
    a = np.array([1.0, 0.0, 0.0])
    u = unit(a - (a @ n) * n)
    v = np.cross(n, u)
    g = np.linspace(-half, half, int(grid_n))
    gx, gy = np.meshgrid(g, g)
    pos = t + gx.ravel()[:, None] * u + gy.ravel()[:, None] * v
    nrm = np.tile(n, (len(pos), 1))
    return pos, nrm, t, n


'''
p.write_text(s[:start] + new + s[end:], encoding='utf-8')
print('target_patch patched')
