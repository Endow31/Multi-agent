import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('def occluded_heightfield(')
end=s.index('class RigidScope:')
new='''def occluded_heightfield(C, dirs, dist, P, nstep=None):
    """Occlusion by a THIN sheet, tested as a sign crossing of the height field.

    The flap is a membrane over an open cave, not a solid half-space.  A ray
    that stays below the membrane is in the cave and is NOT occluded; only a
    ray that crosses the membrane is.  The earlier version tested
    "ray z < sheet z", which marked the whole cave as solid and made every
    under-tent view fail.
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
    return cross.any(1)


'''
io.open(p,'w',encoding='utf-8').write(s[:start]+new+s[end:])
print('occlusion fixed')
