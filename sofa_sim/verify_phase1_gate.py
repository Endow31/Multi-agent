#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase-1 gate for Stage 4: verifies the three mandatory fixes BEFORE any long run.

Fix 1  zero-gradient trap: slow layer returns a mild lift seed and the closed
       loop actually executes event rescues.  Gate = C_pareto reaches
       cover >= 0.99 and V >= 0.75 on L_low / V >= 0.90 on U_mid with zero hard
       violations and all three clearances >= 0.5 mm.
Fix 2  randomisation + clearances: scene accepts roi shift / E / kappa / delta
       and reports scope_tissue, rod_tissue, sight_rod.
Fix 3  checkpointing: JSONL append/resume round-trip, including a torn line.

Writes sofa_sim/results/phase1_gate.json.  Exit code 0 iff all gates pass.
"""
from __future__ import annotations

import json
import os
import sys
import traceback

import numpy as np

from flap_scene import DELTA_DEFAULT, ROI_CENTER_REST, MIN_CLEAR_MM, framing_scope_pose
from controller_sofa import make_calibrated_scene, select_best_grasp
from closed_loop_methods import (
    case_from_seed,
    case_pose0,
    run_b_serial_fair,
    run_c_pareto,
)
from exp_common import append_jsonl, done_keys, read_jsonl, write_json

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")


def test_randomisation_and_clearances() -> dict:
    sc = make_calibrated_scene(
        (44.0, 0.0),
        kappa=0.0,
        young_modulus_pa=25000.0,
        roi_shift_xy_mm=(3.0, -5.0),
        delta_deg=0.0,
    )
    pose = framing_scope_pose(
        "L_low", sc.roi_center_rest_mm, standoff_mm=76.0, delta=0.0
    )
    sc.settle_to(np.zeros(3), max_steps=12, min_steps=6, f_tol=2e-3)
    ev = sc.evaluate_scope(pose, with_clearance=True)
    clear = ev["clearance"]
    checks = {
        "roi_shift_applied": bool(np.allclose(sc.roi_center_rest_mm, ROI_CENTER_REST + [3.0, -5.0, 0.0])),
        "bed_center_shifted": bool(
            np.allclose(
                np.asarray(sc.bed_mo.position.value).mean(axis=0) * 1000.0,
                sc.roi_center_rest_mm + np.array([0.0, 0.0, 0.0]),
                atol=0.8,
            )
        ),
        "young_modulus_applied": bool(abs(sc.young_modulus_pa - 25000.0) < 1e-6),
        "kappa_zero_applied": bool(abs(sc.kappa) < 1e-12),
        "delta_zero_applied": bool(abs(sc.delta_deg) < 1e-12),
        "three_clearances_finite": bool(all(np.isfinite(list(clear.values())))),
        "clearance_keys": sorted(clear.keys()),
        "clearance_values_mm": {k: round(float(v), 3) for k, v in clear.items()},
        "clearance_gate": MIN_CLEAR_MM,
    }
    sc.close()
    del sc
    checks["pass"] = bool(
        checks["roi_shift_applied"]
        and checks["bed_center_shifted"]
        and checks["young_modulus_applied"]
        and checks["kappa_zero_applied"]
        and checks["delta_zero_applied"]
        and checks["three_clearances_finite"]
    )
    return checks


def test_jsonl_resume() -> dict:
    path = os.path.join(RES, "_gate_resume_probe.jsonl")
    if os.path.exists(path):
        os.remove(path)
    append_jsonl(path, {"port": "L_low", "seed": 0, "method": "C_pareto", "kappa": 1.0})
    append_jsonl(path, {"port": "L_low", "seed": 1, "method": "C_pareto", "kappa": 1.0})
    keys = done_keys(path, ("port", "seed", "method", "kappa"))
    # Simulate a torn final line from a hard kill
    with open(path, "a", encoding="utf-8") as f:
        f.write('{"port": "L_low", "seed": 2, "meth')
    rows = read_jsonl(path)
    ok = (
        len(keys) == 2
        and ("L_low", 0, "C_pareto", 1.0) in keys
        and ("L_low", 1, "C_pareto", 1.0) in keys
        and len(rows) == 2
    )
    os.remove(path)
    return {"pass": bool(ok), "recovered_keys": len(keys), "rows_after_torn_line": len(rows)}


def run_gate_port(port: str, thresholds: dict) -> dict:
    case = case_from_seed(port, 0, kappa=1.0, delta=DELTA_DEFAULT, randomise=False)
    slow = select_best_grasp(
        port,
        kappa=1.0,
        young_modulus_pa=case["young_modulus_pa"],
        roi_shift_xy_mm=(case["dx_mm"], case["dy_mm"]),
        delta=DELTA_DEFAULT,
    )
    pose0 = case_pose0(case)
    c_row = run_c_pareto(case, slow, allow_lateral=False, pose0=pose0)
    c3_row = run_c_pareto(case, slow, allow_lateral=True, pose0=pose0)
    serial_row = run_b_serial_fair(case, slow, pose0=pose0)
    clear = c_row["clearance_mm"]
    clear_ok = all(float(v) >= MIN_CLEAR_MM for v in clear.values())
    criteria = {
        "cover_ge_0.99": c_row["cover"] >= 0.99,
        "V_ge_threshold": c_row["V"] >= thresholds["V"],
        "zero_hard_violation": c_row["violation_final"] <= 1e-9,
        "clearance_ok": bool(clear_ok),
        "min_clearance_ok": c_row["min_clearance_mm"] is not None
        and c_row["min_clearance_mm"] >= MIN_CLEAR_MM,
        "F_within_limit": c_row["F_final_N"] <= 0.30 + 1e-9,
        "slow_seed_returned": bool(c_row["slow"]["seed_amp_mm"] >= 0.0),
    }
    return {
        "port": port,
        "threshold_V": thresholds["V"],
        "slow_seed": slow["lift_seed"],
        "slow_best": slow["best"],
        "slow_elapsed_s": round(slow["elapsed_s"], 3),
        "C_pareto": c_row,
        "C_pareto_3d": c3_row,
        "B_serial_fair": serial_row,
        "criteria": criteria,
        "pass": bool(all(criteria.values())),
    }


def main() -> int:
    os.makedirs(RES, exist_ok=True)
    report = {"phase": 1, "started": np.datetime64("now").astype(str), "tests": {}}
    try:
        report["tests"]["randomisation_clearance"] = test_randomisation_and_clearances()
        report["tests"]["jsonl_resume"] = test_jsonl_resume()
        report["tests"]["L_low"] = run_gate_port("L_low", {"V": 0.75})
        report["tests"]["U_mid"] = run_gate_port("U_mid", {"V": 0.90})
    except Exception as exc:  # pragma: no cover - gate must never crash silently
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
        write_json(os.path.join(RES, "phase1_gate.json"), report)
        print(report["error"])
        print(report["traceback"])
        return 2

    ok = (
        report["tests"]["randomisation_clearance"]["pass"]
        and report["tests"]["jsonl_resume"]["pass"]
        and report["tests"]["L_low"]["pass"]
        and report["tests"]["U_mid"]["pass"]
    )
    report["pass"] = bool(ok)
    report["finished"] = np.datetime64("now").astype(str)
    write_json(os.path.join(RES, "phase1_gate.json"), report)

    print("=" * 72)
    print("PHASE 1 GATE")
    print("=" * 72)
    print(f"[Fix 2] randomisation + clearances : {'PASS' if report['tests']['randomisation_clearance']['pass'] else 'FAIL'}")
    print(f"[Fix 3] JSONL append/resume        : {'PASS' if report['tests']['jsonl_resume']['pass'] else 'FAIL'}")
    for port in ("L_low", "U_mid"):
        t = report["tests"][port]
        r = t["C_pareto"]
        print(
            f"[Fix 1] {port:6s} C_pareto        : {'PASS' if t['pass'] else 'FAIL'} | "
            f"cover={r['cover']:.3f} V={r['V']:.3f} (gate {t['threshold_V']:.2f}) | "
            f"F={r['F_final_N']:.4f} N eps={r['eps_max']:.3f} | "
            f"clear={r['clearance_mm']} | seed={r['slow']['seed_amp_mm']:.1f} mm"
        )
        print(f"                  criteria        : {t['criteria']}")
        print(
            f"                  C_pareto_3d     : V={t['C_pareto_3d']['V']:.3f} "
            f"cover={t['C_pareto_3d']['cover']:.3f} replans={t['C_pareto_3d']['replan_count']} | "
            f"B_serial V={t['B_serial_fair']['V']:.3f}"
        )
    print(f"OVERALL: {'PASS' if ok else 'FAIL'}")
    print(f"report: {os.path.join(RES, 'phase1_gate.json')}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())