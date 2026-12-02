# -*- coding: utf-8 -*-
import sys, time, os
sys.path.insert(0, 'sim')

def one(args):
    import numpy as np
    import scene_v6 as s6
    port = np.asarray(s6.PORTS['U_mid'][0], float)
    psi, rho, kappa = args
    t0 = time.perf_counter()
    got = s6.search_pose(port, 30.0, psi, rho, kappa=kappa, require_hard=True,
                         refine=0, polar_max=32.0, n_polar=8, n_az=24, n_s=25)
    return float(time.perf_counter() - t0), None if got is None else float(got['V'])

if __name__ == '__main__':
    from multiprocessing import Pool
    jobs = [(72.0, 16.0, 1.0)] * 16 + [(72.0, 16.0, 0.0)] * 16
    for procs in (1, 4, 8, 16):
        t0 = time.perf_counter()
        if procs == 1:
            res = [one(j) for j in jobs]
        else:
            with Pool(processes=procs) as pool:
                res = pool.map(one, jobs, chunksize=1)
        print('procs', procs, 'wall', round(time.perf_counter() - t0, 2),
              'mean_task', round(1000 * sum(r[0] for r in res) / len(res), 1), 'ms',
              'hits', sum(r[1] is not None for r in res), flush=True)
