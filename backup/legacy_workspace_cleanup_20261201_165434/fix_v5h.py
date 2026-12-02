from pathlib import Path
p = Path('sim/metrics_v5.py')
s = p.read_text(encoding='utf-8')
start = s.index('def target_geometry(')
end = s.index('def centering(')
new = '''def target_geometry(pos, nrm, C, n_axis, dist=None):
    """Pinhole projection, incidence and axial depth for one pose.

    For a point X, the camera ray r = X-C has axial depth z = r.n_axis and
    lateral components (r.right, r.up).  The normalized image radius is
    sqrt(xr^2+xu^2)/z / tan(FOV_HALF).  The first draft normalized by |r|,
    which is only the small-angle approximation and reported res>1 for a
    target that was actually well inside the cone.
    """
    pos = np.asarray(pos, float); nrm = np.asarray(nrm, float)
    C = np.asarray(C, float); n_axis = s5.unit(n_axis)
    d = pos - C
    rng = np.linalg.norm(d, axis=1)
    dirs = d / np.maximum(rng[:, None], 1e-12)
    right, up = look_at_frame(n_axis)
    z = d @ n_axis
    front = z > 1.0
    res = np.full(len(pos), np.inf)
    xr = d @ right
    xu = d @ up
    res[front] = np.sqrt(xr[front] ** 2 + xu[front] ** 2) / z[front] / np.tan(np.deg2rad(FOV_HALF))
    fov = front & (res <= 1.0)
    # incidence uses the line of sight towards the camera: theta in [0, 90]
    inc = np.clip(((-dirs) * nrm).sum(1), -1.0, 1.0)
    theta = np.degrees(np.arccos(inc))
    inc_ok = inc > np.cos(np.deg2rad(THETA_MAX))
    if dist is not None:
        z = np.asarray(dist, float)
    return dict(dirs=dirs, dist=z, range=rng, fov=fov, theta=theta,
                inc_ok=inc_ok, res=res, right=right, up=up)


'''
p.write_text(s[:start] + new + s[end:], encoding='utf-8')
print('camera patched')
