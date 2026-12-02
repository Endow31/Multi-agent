import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''def geometry(x, port, dx):
    """Return continuous geometry + a true-model evaluation."""
    C, roll, L = x_to_pose(x, port)
    if not (0.0 <= C[2] <= 85.0):
        return None
    P = s5.mesh(L)''','''def geometry(x, port, dx):
    """Return continuous geometry + a true-model evaluation."""
    C, roll, L = x_to_pose(x, port)
    if not (0.0 <= C[2] <= 85.0):
        return None
    # finite differences may step just outside the cached range; clamp so the
    # Jacobian is defined at the boundary instead of raising.
    L = float(np.clip(L, 0.0, 44.0))
    P = s5.mesh(L)''')
s=s.replace('''def true_eval(x, port, dx):
    C, roll, L = x_to_pose(x, port)
    if not (0.0 <= C[2] <= 85.0):
        return None
    P = s5.mesh(L)''','''def true_eval(x, port, dx):
    C, roll, L = x_to_pose(x, port)
    if not (0.0 <= C[2] <= 85.0):
        return None
    L = float(np.clip(L, 0.0, 44.0))
    P = s5.mesh(L)''')
io.open(p,'w',encoding='utf-8').write(s)
print('clipped FD at cache bounds')
