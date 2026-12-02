from pathlib import Path
p = Path("sim/exp_v6_closed_loop.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''                timing={k2: (float(v) / max(1, int(tacc["n"])))
                        for k2, v in tacc.items()
                        if k2 not in ("qp_iters", "n")},
                qp_iters=int(tacc["qp_iters"]))''', '''                timing={k2: float(v) for k2, v in tacc.items()
                        if k2 not in ("qp_iters",)},
                qp_iters=int(tacc["qp_iters"]))''')
p.write_text(s, encoding="utf-8", newline="\n")

p = Path("sim/exp_v6_timing.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''    out["p50_end_to_end_ms"] = float(1000 * np.percentile(all_e2e, 50))''', '''    out["p50_end_to_end_ms"] = float(1000 * np.percentile(all_e2e, 50))''')
p.write_text(s, encoding="utf-8", newline="\n")
print("reverted timing")
