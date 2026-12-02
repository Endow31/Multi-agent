from pathlib import Path
t=Path("sim/exp_v6_closed_loop.py").read_text(encoding="utf-8").splitlines()
for i,l in enumerate(t,1):
    if any(s in l for s in ("timing","online","perf_counter","verify","grad","plan_sec")):
        print(i,l)
