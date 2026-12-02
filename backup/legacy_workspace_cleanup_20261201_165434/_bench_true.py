import sys, time, numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
for x in ([20.,180.,190.,0.,72.,16.],[20.,180.,160.,0.,68.,16.]):
    x = np.array(x); tacc = dict(grad=0., qp=0., verify=0., step=0., n=0, qp_iters=0)
    t=time.perf_counter()
    for _ in range(20): e = cl.true_eval(x, p, 1.0, tacc)
    print(x[4:], "total ms/step", round(1000*(time.perf_counter()-t)/20,2), "verify acc", round(1000*tacc["verify"]/20,2), "e", None if e is None else round(e["V"],3))
