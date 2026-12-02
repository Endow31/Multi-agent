import sys, time
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
for mode in ("C", "C-local"):
    t = time.perf_counter(); r = cl.run(mode, 1.0, nsteps=5); print(mode, "wall", round(time.perf_counter()-t, 2), "timing", {k: round(1000*v, 2) for k, v in r["timing"].items()})
