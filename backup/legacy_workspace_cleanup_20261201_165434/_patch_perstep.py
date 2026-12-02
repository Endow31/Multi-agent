from pathlib import Path
p = Path("sim/exp_v6_closed_loop.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''                timing={k2: float(v) for k2, v in tacc.items()
                        if k2 not in ("qp_iters",)},''', '''                # Per-step means, so the JSON cannot be mistaken for totals.
                timing={k2: float(v) / max(1, int(tacc["n"]))
                        for k2, v in tacc.items()
                        if k2 not in ("qp_iters", "n")},''')
s = s.replace('''                qp_iters=int(tacc["qp_iters"]))''', '''                qp_iters=int(tacc["qp_iters"]),
                timing_unit="s/step")''')
p.write_text(s, encoding="utf-8", newline="\n")
print("patched per-step")
