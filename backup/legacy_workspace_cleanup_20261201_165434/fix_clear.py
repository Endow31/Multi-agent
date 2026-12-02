import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('def clearance_along_shaft(')
end=s.index('def roi_clear_of_shaft(')
new='''def clearance_along_shaft(P, C, port, r_tissue=3.0, n_samp=60):
    """Minimum clearance between the shaft and the thin sheet (sign-aware).

    A shaft inside the open cave under the tent is valid; what matters is the
    distance to the membrane, not whether it is below it.  Crossing the sheet
    is a violation and returns a negative clearance.
    """
    C = np.asarray(C, float); port = np.asarray(port, float)
    s = np.linspace(0.0, 1.0, n_samp)
    pts = C[None, :] + s[:, None] * (port - C)[None, :]
    zf, inside = _bilinear(*s5.grid(P), pts[:, 0], pts[:, 1])
    h = pts[:, 2] - zf
    valid = inside & np.isfinite(h)
    cross = valid[:-1] & valid[1:] & (np.sign(h[:-1]) != np.sign(h[1:]))
    if cross.any():
        return -1.0
    gap = np.abs(h[valid])
    if not len(gap):
        return np.inf
    return float(gap.min()) - r_tissue


'''
io.open(p,'w',encoding='utf-8').write(s[:start]+new+s[end:])
print('clearance fixed')
