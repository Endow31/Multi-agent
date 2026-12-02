import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('def occluded_heightfield(')
end=s.index('class RigidScope:')
new='''def occluded_heightfield(C, dirs, dist, P, nstep=None, self_xy=None, self_r=9.0):
    """Occlusion by a thin sheet, with optional exclusion of the target's own patch.

    The flap is a membrane over an open cave, so a ray below the membrane is in
    the cave and is not occluded; only a sign crossing of h = z_ray - z_sheet
    counts (the earlier "below the surface" test marked the whole cave solid).

    For a surface-attached ROI (kappa=1), the membrane at the target is the
    target itself, not an occluder.  ``self_xy`` / ``self_r`` mask out crossings
    that occur within a disk around the target's (x,y), so a marker point on
    the sheet does not occlude itself.
    """
    xs, ys, Z = grid(P)
    C = np.asarray(C, float)
    dirs = np.asarray(dirs, float)
    dist = np.asarray(dist, float)
    if nstep is None:
        nstep = int(np.clip(np.ceil(np.max(dist)) / 0.5, 32, 220))
    s = np.linspace(0.015, 0.985, nstep)[None, :]
    pts = C[None, None, :] + s[:, :, None] * dist[:, None, None] * dirs[:, None, :]
    zf, inside = _bilinear(xs, ys, Z, pts[:, :, 0], pts[:, :, 1])
    h = pts[:, :, 2] - zf
    valid = inside & np.isfinite(h)
    cross = (valid[:, :-1] & valid[:, 1:] &
             (np.sign(h[:, :-1]) != np.sign(h[:, 1:])))
    if self_xy is not None:
        sx, sy = float(self_xy[0]), float(self_xy[1])
        pm = pts[:, :-1, :]
        d2 = (pm[:, :, 0] - sx) ** 2 + (pm[:, :, 1] - sy) ** 2
        cross = cross & (d2 > float(self_r) ** 2)
    return cross.any(1)


'''
io.open(p,'w',encoding='utf-8').write(s[:start]+new+s[end:])
print('self mask added')
