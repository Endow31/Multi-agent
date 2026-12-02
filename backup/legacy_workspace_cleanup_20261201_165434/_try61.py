# -*- coding: utf-8 -*-
import sys, time
sys.path.insert(0, 'sim')

def main():
    import exp_v6_closed_loop as cl
    for m in ('C', 'C-local'):
        t = time.time()
        r = cl.run(m, 1.0, nsteps=20)
        ts = r['timing_summary']
        print(m, 'succ', round(r['succ'], 3), 'first', r['first_success'],
              'plan', round(r['plan_sec_once'], 3),
              'online', round(ts['online_total_ms'], 2),
              'sum', round(ts['components_sum_ms'], 2),
              'wall', round(time.time() - t, 1), flush=True)
        print('  ts', {k: round(v, 2) for k, v in ts.items()}, flush=True)

if __name__ == '__main__':
    main()
