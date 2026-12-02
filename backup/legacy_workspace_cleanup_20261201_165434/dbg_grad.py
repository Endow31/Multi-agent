import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''    g, f0 = grad_fd(x, port, dx, tacc=tacc)
    # scale: beta/az deg, insertion mm, roll deg, L mm''','''    g, f0 = grad_fd(x, port, dx, tacc=tacc)
    print('    dbg g=', np.round(g, 5), 'f0=', round(f0, 3))''')
io.open(p,'w',encoding='utf-8').write(s)
