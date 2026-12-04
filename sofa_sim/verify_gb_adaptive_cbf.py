#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase-1 gate: tuned Smooth-RLS + DT-CBF on Benchmark 2 (seeds 0..4, kappa=1).

Gate (means over 5 seeds):
  U_mid: cover_cvs >= 0.88, V >= 0.72, hard_ok >= 90%, step <= 65 ms
  L_low: cover_cvs >= 0.82, V >= 0.56, F_final < B_serial_fair, hard >= 90%, <= 65 ms
Writes results/v7_gb_adaptive_verify.json (the old pre-tuning JSON is preserved).
"""
from __future__ import annotations

import json
import os
import numpy as np

from gb_closed_loop import (
    gb_case_from_seed, gb_compute_slow, run_b_serial_fair, run_c_pareto,
)
from gb_controller import case_pose0
from v7_adaptive import run_adaptive

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")


def main() -> int:
    rows = []
    gate = {}
    for port in ("L_low", "U_mid"):
        print(f"\n================ Benchmark 2: {port} (seeds 0..4, kappa=1) ================")
        ser, fd, ac, nocbf = [], [], [], []
        for s in range(5):
            case = gb_case_from_seed(port, s, kappa=1.0, delta=30.0, randomise=True)
            slow = gb_compute_slow(case)
            pose0 = case_pose0(case)
            r_ser = run_b_serial_fair(case, slow, pose0=pose0)
            r_fd = run_c_pareto(case, slow, allow_lateral=False, pose0=pose0)
            r_ac = run_adaptive(case, slow, model="B2", use_cbf=True, pose0=pose0)
            r_nc = run_adaptive(case, slow, model="B2", use_cbf=False, pose0=pose0)
            ser.append(r_ser); fd.append(r_fd); ac.append(r_ac); nocbf.append(r_nc)
            for r in (r_ser, r_fd, r_ac, r_nc):
                row = {k: r.get(k) for k in (
                    "method", "port", "seed", "V", "cover", "F_final_N", "F_peak_N",
                    "eps_max", "roi_drag_mm", "hard_ok", "steps", "step_total_ms",
                    "sofa_ms", "osqp_ms", "geom_ms", "min_clear_mm")}
                row["kappa"] = 1.0
                row["delta_deg"] = 30.0
                rows.append(row)
            print(f"  s={s} | Serial V={r_ser['V']:.3f} cov={r_ser['cover']:.2f} F={r_ser['F_final_N']:.2f} "
                  f"{r_ser['hard_ok']} {r_ser['step_total_ms']:.0f}ms || FD V={r_fd['V']:.3f} "
                  f"cov={r_fd['cover']:.2f} F={r_fd['F_final_N']:.2f} {r_fd['step_total_ms']:.0f}ms || "
                  f"CBF V={r_ac['V']:.3f} cov={r_ac['cover']:.3f} F={r_ac['F_final_N']:.2f} "
                  f"eps={r_ac['eps_max']:.2f} {r_ac['hard_ok']} {r_ac['step_total_ms']:.0f}ms")
        means = {}
        for name, lst in (("B_serial_fair", ser), ("C_pareto", fd),
                          ("C_adaptive_cbf", ac), ("C_adaptive_nocbf", nocbf)):
            means[name] = {
                "V": round(float(np.mean([r["V"] for r in lst])), 4),
                "cover": round(float(np.mean([r["cover"] for r in lst])), 4),
                "F_final_N": round(float(np.mean([r["F_final_N"] for r in lst])), 4),
                "eps_max": round(float(np.mean([r["eps_max"] for r in lst])), 4),
                "hard_ok": round(float(np.mean([r["hard_ok"] for r in lst])), 4),
                "step_total_ms": round(float(np.mean([r["step_total_ms"] for r in lst])), 2),
            }
        if port == "U_mid":
            g = means["C_adaptive_cbf"]
            gate[port] = {
                "cover_ge_0.88": bool(g["cover"] >= 0.88),
                "V_ge_0.72": bool(g["V"] >= 0.72),
                "hard_ge_0.90": bool(g["hard_ok"] >= 0.90),
                "step_le_65ms": bool(g["step_total_ms"] <= 65.0),
            }
        else:
            g = means["C_adaptive_cbf"]
            gate[port] = {
                "cover_ge_0.82": bool(g["cover"] >= 0.82),
                "V_ge_0.56": bool(g["V"] >= 0.56),
                "F_lt_serial": bool(g["F_final_N"] < means["B_serial_fair"]["F_final_N"]),
                "hard_ge_0.90": bool(g["hard_ok"] >= 0.90),
                "step_le_65ms": bool(g["step_total_ms"] <= 65.0),
            }
        gate[port]["pass"] = bool(all(v for k, v in gate[port].items() if k != "pass"))
        print(f"--- {port} means ---")
        for name, m in means.items():
            print(f"  {name:16s} V={m['V']:.3f} cov={m['cover']:.3f} F={m['F_final_N']:.3f} "
                  f"eps={m['eps_max']:.2f} hard={m['hard_ok']*100:.0f}% ms={m['step_total_ms']:.1f}")
        print(f"  gate: {gate[port]}")

    out = {"phase": 1, "benchmark": "B2", "kappas": [1.0], "seeds": [0, 1, 2, 3, 4],
           "gate": gate, "rows": rows,
           "pass": bool(all(gate[p]["pass"] for p in ("L_low", "U_mid")))}
    path = os.path.join(RES, "v7_gb_adaptive_verify.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\nOVERALL: {'PASS' if out['pass'] else 'FAIL'}")
    print(f"[Saved] {path}")
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
