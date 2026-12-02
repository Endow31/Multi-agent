from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
start=s.index('def roll_axis(')
end=s.index('def roll_for_downward(')
new='''def roll_axis(u, delta_deg, roll_deg, ref=None):
    """Optical axis of a rigid bevel scope.

    The bevel is a FIXED cut at angle delta measured from the shaft *towards the
    proximal end of the shaft*, i.e. the optical axis makes an angle of
    (180-delta) with the forward shaft direction u = port->tip.  This is the
    clinical convention: a 30 deg laparoscope has its lens window cut so that,
    with the shaft horizontal, the view is 30 deg off the shaft but tilted
    *back* towards the surgeon's side; combining that with the downward pitch of
    the shaft yields a downward-looking field.  The first draft rotated u
    forward by +delta, which is the 150 deg (reflected) angle and forced the
    roll to point the view upward to see a horizontal bed.

    roll rotates the lateral component about u; roll=0 puts it towards +x.
    """
    u = unit(u)
    ref = np.array([1.0, 0.0, 0.0]) if ref is None else np.asarray(ref, float)
    w = ref - (ref @ u) * u
    if np.linalg.norm(w) < 1e-8:
        a = np.array([0.0, 0.0, 1.0]) if abs(u[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
        w = np.cross(u, a)
    w = unit(w)
    d = np.deg2rad(delta_deg); r = np.deg2rad(roll_deg)
    b0 = np.cos(d) * u + np.sin(d) * w
    c, sn = np.cos(r), np.sin(r)
    b = b0 * c + np.cross(u, b0) * sn + u * (u @ b0) * (1 - c)
    return unit(b)


'''
p.write_text(s[:start]+new+s[end:],encoding='utf-8')
print('roll_axis sign patched')
