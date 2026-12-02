import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''    x = np.array([beta0, az0, 140.0, 0.0, 20.0])
    x[2] = float(np.linalg.norm(t0 - port) - 40.0)''','''    # Initialise from the best admissible pose at the first state, not from an
    # arbitrary zero-roll pose: on a 20-35 deg flat entry the 30 deg bevel must
    # be rolled to look down at all, so roll is a real state variable.
    b0 = s5.search_pose(P0, port, DELTA, pos0, nrm0, t0, u0,
                        s_range=(60, 240), polar_max=30.0, n_polar=6,
                        n_az=16, n_s=22, require_hard=True)
    if b0 is None:
        raise RuntimeError("no admissible initial pose")
    u_init = s5.unit(np.asarray(b0["tip"], float) - port)
    beta_init = float(np.degrees(np.arcsin(abs(u_init[2]))))
    az_init = float(np.degrees(np.arctan2(u_init[1], u_init[0])))
    x = np.array([beta_init, az_init, float(b0["s"]), float(b0["roll"]), 20.0])''')
# roll box constraint must wrap: replace absolute roll constraint with a local delta formulation
s=s.replace('''    # box constraints on the *absolute* next state, expressed as A x <= u
    A = np.vstack([np.eye(NX), -np.eye(NX)])
    u = np.array([BETA_MAX, 360.0, S_MAX, 1e9, L_MAX,
                  -BETA_MIN, 360.0, -S_MIN, 1e9, -L_MAX], float)''','''    # box constraints on the *absolute* next state, expressed as A x <= u.
    # azimuth and roll are periodic: leave them to the trust region below.
    A = np.vstack([np.eye(NX)[[0, 2, 4]], -np.eye(NX)[[0, 2, 4]]])
    u = np.array([BETA_MAX, S_MAX, L_MAX, -BETA_MIN, -S_MIN, -L_MAX], float)''')
s=s.replace('''    A = np.vstack([A, np.eye(NX), -np.eye(NX)])
    u = np.concatenate([u, x + np.array([6.0, 20.0, 20.0, DROLL_MAX, 6.0]),
                        -x + np.array([6.0, 20.0, 20.0, DROLL_MAX, 6.0])])''','''    A = np.vstack([A, np.eye(NX), -np.eye(NX)])
    u = np.concatenate([u, x + np.array([6.0, 20.0, 20.0, DROLL_MAX, 6.0]),
                        -x + np.array([6.0, 20.0, 20.0, DROLL_MAX, 6.0])])''')
io.open(p,'w',encoding='utf-8').write(s)
print('patched init and box constraints')
