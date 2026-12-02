from pathlib import Path
p = Path("sim/exp_v6_closed_loop.py")
s = p.read_text(encoding="utf-8")
s = s.replace('tacc["qp_iters"] += int(res.nit)', 'tacc["qp_iters"] = tacc.get("qp_iters", 0) + int(res.nit)')
s = s.replace('tacc["grad"] += time.perf_counter() - t0', 'tacc["grad"] = tacc.get("grad", 0.0) + time.perf_counter() - t0')
s = s.replace('tacc["qp"] += time.perf_counter() - t0', 'tacc["qp"] = tacc.get("qp", 0.0) + time.perf_counter() - t0')
s = s.replace('tacc["verify"] += time.perf_counter() - t0', 'tacc["verify"] = tacc.get("verify", 0.0) + time.perf_counter() - t0')
p.write_text(s, encoding="utf-8", newline="\n")
print("patched")
