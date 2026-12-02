import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
anchor='''    if best is not None and refine > 0:'''
insert='''    if best is None and refine > 0:
        # Fallback when the coarse spherical grid misses a narrow admissible
        # arc (a real failure mode: U_left + 0 deg was missed entirely at a
        # 5 deg polar step).  A deterministic low-discrepancy scan over the
        # same 3-DoF direction/insertion space is cheap enough (a few thousand
        # candidates) and only runs when the coarse pass found nothing.
        def _halton(n, base):
            out = np.zeros(n)
            for i in range(n):
                f = 1.0; r = 0.0; k = i + 1
                while k > 0:
                    f /= base
                    r += f * (k % base)
                    k //= base
                out[i] = r
            return out
        n_pert = 6000
        h1 = _halton(n_pert, 2); h2 = _halton(n_pert, 3); h3 = _halton(n_pert, 5)
        a = np.array([0.0, 0.0, 1.0]) if abs(nominal_u[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        e1 = unit(np.cross(nominal_u, a)); e2 = np.cross(nominal_u, e1)
        for k in range(n_pert):
            pol = float(h1[k] * polar_max)
            az = float(h2[k] * 360.0)
            s_ins = float(s_range[0] + h3[k] * (s_range[1] - s_range[0]))
            u = unit(np.cos(np.deg2rad(pol)) * nominal_u +
                     np.sin(np.deg2rad(pol)) *
                     (np.cos(np.deg2rad(az)) * e1 + np.sin(np.deg2rad(az)) * e2))
            C = port + s_ins * u
            r = upright_roll(u, delta) if delta <= 1e-9 else best_roll(u, delta, C, target)
            got = _pose_ok(P, port, delta, C, r, target, pos, nrm, require_hard,
                           down_only, beta_range, derotate)
            if got is not None and (best is None or got[0] > best[0]):
                best = got
    if best is not None and refine > 0:'''
assert anchor in s
s=s.replace(anchor,insert,1)
io.open(p,'w',encoding='utf-8').write(s)
print('halton fallback installed')
