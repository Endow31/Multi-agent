import sys, numpy as np
sys.path.insert(0, 'sim')
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS['U_mid'][0], float)
x = np.array([22., 180., 190., 0., 51.9, 10.2])
tacc = dict(grad=0., qp=0., verify=0., step=0., n=0, qp_iters=0)
for k in range(5):
    xt, rn, J = cl.qp_step(x, p, 1.0, tacc)
    print('k', k, 'x', np.round(x, 2), 'd', np.round(xt - x, 3))
    g = cl.geometry(xt, p, 1.0)
    print(' g prog', None if g is None else round(g['progress'], 3), 'sight', None if g is None else round(g['sight_clear'], 1), 'shaft', None if g is None else round(g['shaft_clear'], 1))
    e = cl.true_eval(xt, p, 1.0)
    print(' e', None if e is None else (round(e['V'], 3), round(e['geom_exposed'], 2), e['usable_hard']))
    x = xt
