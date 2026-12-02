import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''    W = np.diag([1.0, 1.0, 0.05, 0.2, 0.5])
    P = W
    q = -0.25 * g''','''    # Maximise  F.d - 0.5 d'D d  ->  minimise 0.5 d'D d - F.d.
    # D is a metric on the 5 DoF so the step is balanced across degrees.
    D = np.diag([1.0, 1.0, 0.05, 0.2, 0.5])
    P = D
    q = -g''')
io.open(p,'w',encoding='utf-8').write(s)
print('objective now max F.d - 0.5 d D d')
