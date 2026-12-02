# -*- coding: utf-8 -*-
import sys, time, os, json
sys.path.insert(0, 'sim')
import numpy as np

def main():
    import scene_v6 as s6
    import slow_plan_v6 as sp
    port = np.asarray(s6.PORTS['U_mid'][0], float)
    for kappa in (1.0, 0.0):
        for nproc in (8, 12, 16):
            x, info = sp.plan(port, 30.0, kappa, n_proc=nproc)
            print('kappa', kappa, 'procs', nproc,
                  'x', None if x is None else np.round(x, 2),
                  't_total', round(info['t_total'], 3),
                  'coarse', round(info['t_coarse'], 3),
                  'ref', round(info['t_refine'], 3),
                  'feas', info['feasible'], flush=True)

if __name__ == '__main__':
    main()
