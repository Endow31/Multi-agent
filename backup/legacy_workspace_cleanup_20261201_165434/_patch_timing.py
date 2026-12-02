from pathlib import Path
p=Path('sim/exp_v6_closed_loop.py')
s=p.read_text(encoding='utf-8')
old='''    for k in range(nsteps):
        t0 = time.perf_counter()
        psi_k = float(psi_seq[k])
'''
new='''    plan_sec = 0.0
    online_n = 0
    online_step_sec = 0.0
    for k in range(nsteps):
        t0 = time.perf_counter()
        psi_k = float(psi_seq[k])
'''
assert old in s
s=s.replace(old,new,1)
old2='''            if mode == "C" and k == 0:
'''
new2='''            if mode == "C" and k == 0:
                _plan_t0 = time.perf_counter()
'''
assert old2 in s
s=s.replace(old2,new2,1)
old3='''                if best_seed is not None:
                    x = project(best_seed[1])
                    print("  C slow plan: psi=%.1f rho=%.1f beta=%.1f s=%.1f V=%.3f" %
                          (x[4], x[5], x[0], x[2],
                           true_eval(x, port, kappa)["V"]), flush=True)
'''
new3='''                plan_sec += time.perf_counter() - _plan_t0
                if best_seed is not None:
                    x = project(best_seed[1])
                    print("  C slow plan: psi=%.1f rho=%.1f beta=%.1f s=%.1f V=%.3f (%.2f s once)" %
                          (x[4], x[5], x[0], x[2],
                           true_eval(x, port, kappa)["V"], plan_sec), flush=True)
'''
assert old3 in s
s=s.replace(old3,new3,1)
old4='''        tacc["step"] += time.perf_counter() - t0
        tacc["n"] += 1
'''
new4='''        dt_step = time.perf_counter() - t0
        tacc["step"] += dt_step
        tacc["n"] += 1
        if mode == "C" and k == 0:
            online_step_sec += max(0.0, dt_step - plan_sec)
        else:
            online_step_sec += dt_step
        online_n += 1
'''
assert old4 in s
s=s.replace(old4,new4,1)
old5='''                timing={k2: float(v) / max(1, int(tacc["n"]))
                        for k2, v in tacc.items()
                        if k2 not in ("qp_iters", "n")},
'''
new5='''                timing={k2: float(v) / max(1, int(tacc["n"]))
                        for k2, v in tacc.items()
                        if k2 not in ("qp_iters", "n")},
                plan_sec_once=float(plan_sec),
                online_timing={"step": float(online_step_sec / max(1, online_n)),
                               "n": int(online_n)},
'''
assert old5 in s
s=s.replace(old5,new5,1)
p.write_text(s,encoding='utf-8')
print('patched timing')
