#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase-A acceptance for Benchmark 2 (anatomical GB + Calot double-tube).

Checks
  1. Mesh: every one of the 540 tetrahedra has strictly positive volume.
  2. Speed: 100 CPU-only steps >= 100 Hz.
  3. Rest occlusion: cover_cvs <= 0.10 at the 30-deg framing pose.
  4. Bidirectional fascia: kappa=1 pulls the Calot tubes 3-15 mm and the
     grasper reaction force is larger than kappa=0 (same displacement).
  5. Grasp lever: neck / body / fundus exposure force and strain.
  6. Three 30-deg scope renders: rest / exposed / over-retracted.

Writes sofa_sim/results/gb_physics_verify.json and exits 0 only if all hard
checks pass (the neck/body lever results are recorded, not required to expose).
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np

from gallbladder_scene import (
    GB_TARGET_CENTER,
    GB_X0,
    GB_X1,
    SofaGallbladderScene,
    build_gb_grid,
    gb_profile,
)
from gb_controller import gb_framing_pose
from exp_common import write_json

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")


def tet_min_volume() -> dict:
    pts, tets = build_gb_grid()
    vols = []
    for t in tets:
        a, b, c, d = pts[t[0]], pts[t[1]], pts[t[2]], pts[t[3]]
        vols.append(float(np.dot(np.cross(b - a, c - a), d - a) / 6.0))
    vols = np.asarray(vols)
    return {
        "n_nodes": int(len(pts)),
        "n_tets": int(len(tets)),
        "min_volume_mm3": float(vols.min()),
        "max_volume_mm3": float(vols.max()),
        "all_positive": bool(np.all(vols > 0.0)),
    }


def speed_test(sc, n: int = 100) -> dict:
    t0 = time.perf_counter()
    for _ in range(n):
        sc.step(1)
    dt = time.perf_counter() - t0
    return {"steps": n, "seconds": round(dt, 4), "hz": round(n / dt, 1)}


def kappa_compare(pose0) -> dict:
    disp = np.array([-8.0, 14.0, 20.0])
    out = {}
    for kappa in (0.0, 1.0):
        sc = SofaGallbladderScene(grasp_name="fundus", kappa=kappa)
        rest_cover = float(sc.evaluate_scope(pose0)["cover"])
        sc.settle_to(disp, max_steps=32, min_steps=8, f_tol=2e-3)
        ev = sc.evaluate_scope(pose0, with_clearance=True)
        out[f"kappa_{int(kappa)}"] = {
            "rest_cover": round(rest_cover, 4),
            "cover_duct": round(float(ev["cover_duct"]), 4),
            "cover_artery": round(float(ev["cover_artery"]), 4),
            "cover_cvs": round(float(ev["cover"]), 4),
            "roi_drag_mm": round(float(ev["roi_drag_mm"]), 3),
            "duct_drag_mm": round(float(ev["duct_drag_mm"]), 3),
            "artery_drag_mm": round(float(ev["artery_drag_mm"]), 3),
            "F_r_N": round(float(ev["F_r"]), 4),
            "eps_max": round(float(ev["eps_max"]), 4),
            "gb_drag_mm": round(float(ev["gb_drag_mm"]), 3),
        }
        sc.close()
        del sc
    out["checks"] = {
        "drag_in_3_15mm": bool(3.0 <= out["kappa_1"]["roi_drag_mm"] <= 15.0),
        "F_k1_gt_k0": bool(out["kappa_1"]["F_r_N"] > out["kappa_0"]["F_r_N"]),
        "k0_drag_small": bool(out["kappa_0"]["roi_drag_mm"] < 1.0),
    }
    out["pass"] = all(out["checks"].values())
    return out


def grasp_lever(pose0) -> dict:
    candidates = {"neck": (14.0, 0.0), "body": (34.0, 0.0), "fundus": (52.0, 0.0)}
    disps = [
        (-8.0, 0.0, 18.0), (-12.0, 0.0, 22.0), (-8.0, 8.0, 20.0),
        (-8.0, 14.0, 20.0), (-16.0, 0.0, 26.0), (-24.0, 0.0, 20.0),
    ]
    out = {}
    for name, (gx, gy) in candidates.items():
        u = (gx - GB_X0) / (GB_X1 - GB_X0)
        _, _, rz = gb_profile(u)
        zb = -8.0 + 1.1 * np.sin(np.pi * u) ** 2
        gp = (gx, gy, zb + rz)
        best = None
        for disp in disps:
            sc = SofaGallbladderScene(grasp_point_mm=gp, kappa=1.0)
            sc.settle_to(np.array(disp, float), max_steps=30, min_steps=8, f_tol=2e-3)
            ev = sc.evaluate_scope(pose0, with_clearance=True)
            rec = {
                "disp_mm": list(disp), "cover": round(float(ev["cover"]), 4),
                "cover_duct": round(float(ev["cover_duct"]), 4),
                "cover_artery": round(float(ev["cover_artery"]), 4),
                "F_r_N": round(float(ev["F_r"]), 4),
                "eps_max": round(float(ev["eps_max"]), 4),
                "roi_drag_mm": round(float(ev["roi_drag_mm"]), 3),
                "roll_deg": round(float(ev["roll_deg"]), 2),
                "V": round(float(ev["V"]), 4),
            }
            if best is None:
                best = rec
            elif rec["cover"] >= 0.99 and best["cover"] < 0.99:
                best = rec
            elif rec["cover"] >= 0.99 and best["cover"] >= 0.99 and rec["F_r_N"] < best["F_r_N"]:
                best = rec
            elif rec["cover"] > best["cover"]:
                best = rec
            sc.close()
            del sc
        out[name] = {
            "best": best,
            "reached_exposure": bool(best["cover"] >= 0.99),
            "within_force_budget": bool(best["cover"] >= 0.99 and 0.05 <= best["F_r_N"] <= 1.0),
        }
    out["pass"] = bool(out["fundus"]["reached_exposure"] and out["fundus"]["within_force_budget"])
    return out


def render_states(pose0) -> dict:
    shots = {
        "rest": (0.0, 0.0, 0.0),
        "exposed": (-12.0, 0.0, 24.0),
        "overretract": (-8.0, 14.0, 20.0),
    }
    out = {}
    for name, disp in shots.items():
        sc = SofaGallbladderScene(grasp_name="fundus", kappa=1.0)
        if any(disp):
            sc.settle_to(np.array(disp, float), max_steps=30, min_steps=8, f_tol=2e-3)
        ev = sc.evaluate_scope(pose0, with_clearance=True)
        path = os.path.join(FIG, f"fig_gb_view_{name}.png")
        sc.render_scope_rgb(
            pose0, path, size=760, draw_overlay=True,
            label_text=(f"{name} | cov={ev['cover']:.2f} V={ev['V']:.2f} "
                        f"F={ev['F_r']:.2f}N drag={ev['roi_drag_mm']:.1f}mm roll={ev['roll_deg']:+.1f}deg"),
        )
        out[name] = {
            "path": path, "disp_mm": list(disp),
            "cover_cvs": round(float(ev["cover"]), 4),
            "cover_duct": round(float(ev["cover_duct"]), 4),
            "cover_artery": round(float(ev["cover_artery"]), 4),
            "V": round(float(ev["V"]), 4), "F_r_N": round(float(ev["F_r"]), 4),
            "eps_max": round(float(ev["eps_max"]), 4),
            "roi_drag_mm": round(float(ev["roi_drag_mm"]), 3),
            "roll_deg": round(float(ev["roll_deg"]), 2),
            "file_size": os.path.getsize(path) if os.path.exists(path) else 0,
        }
        sc.close()
        del sc
    return out


def main() -> int:
    os.makedirs(RES, exist_ok=True)
    os.makedirs(FIG, exist_ok=True)
    report = {"phase": "A", "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        report["mesh"] = tet_min_volume()
        sc = SofaGallbladderScene(grasp_name="fundus", kappa=1.0)
        pose0 = gb_framing_pose("L_low", GB_TARGET_CENTER)
        report["framing_pose"] = {k: round(float(pose0[k]), 4) for k in ("beta", "az_rel", "s_ins")}
        rest = sc.evaluate_scope(pose0, with_clearance=True)
        report["rest"] = {
            "cover_cvs": round(float(rest["cover"]), 4),
            "cover_duct": round(float(rest["cover_duct"]), 4),
            "cover_artery": round(float(rest["cover_artery"]), 4),
            "F_r_N": round(float(rest["F_r"]), 4),
            "eps_max": round(float(rest["eps_max"]), 4),
            "clearance_mm": {k: round(float(v), 3) for k, v in rest["clearance"].items()},
        }
        report["speed"] = speed_test(sc, 100)
        sc.close()
        del sc

        report["rest_occlusion_pass"] = bool(report["rest"]["cover_cvs"] <= 0.10)
        report["speed_pass"] = bool(report["speed"]["hz"] >= 100.0)
        report["coupling"] = kappa_compare(pose0)
        report["grasp_lever"] = grasp_lever(pose0)
        report["renders"] = render_states(pose0)
        report["renders_pass"] = bool(all(v["file_size"] > 10000 for v in report["renders"].values()))
    except Exception as exc:
        import traceback
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
        write_json(os.path.join(RES, "gb_physics_verify.json"), report)
        print(report["error"])
        print(report["traceback"])
        return 2

    report["pass"] = bool(
        report["mesh"]["all_positive"]
        and report["speed_pass"]
        and report["rest_occlusion_pass"]
        and report["coupling"]["pass"]
        and report["grasp_lever"]["pass"]
        and report["renders_pass"]
    )
    report["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_json(os.path.join(RES, "gb_physics_verify.json"), report)

    print("=" * 72)
    print("BENCHMARK 2 / PHASE A GATE")
    print("=" * 72)
    print(f"[mesh] {report['mesh']['n_nodes']} nodes / {report['mesh']['n_tets']} tets, "
          f"min V={report['mesh']['min_volume_mm3']:.4g} mm3 -> {'PASS' if report['mesh']['all_positive'] else 'FAIL'}")
    print(f"[speed] {report['speed']['hz']:.1f} Hz -> {'PASS' if report['speed_pass'] else 'FAIL'}")
    print(f"[rest] cover_cvs={report['rest']['cover_cvs']:.3f} (<=0.10) -> {'PASS' if report['rest_occlusion_pass'] else 'FAIL'}")
    c = report["coupling"]
    print(f"[coupling] drag k0={c['kappa_0']['roi_drag_mm']:.2f} mm, k1={c['kappa_1']['roi_drag_mm']:.2f} mm; "
          f"F k0={c['kappa_0']['F_r_N']:.3f}, k1={c['kappa_1']['F_r_N']:.3f} N -> {'PASS' if c['pass'] else 'FAIL'} {c['checks']}")
    for name, g in report["grasp_lever"].items():
        if name == "pass":
            continue
        b = g["best"]
        print(f"[lever] {name:6s}: cover={b['cover']:.2f} F={b['F_r_N']:.3f} N eps={b['eps_max']:.2f} "
              f"drag={b['roi_drag_mm']:.2f} mm -> reached={g['reached_exposure']} budget={g['within_force_budget']}")
    print(f"[renders] {report['renders_pass']} -> " + ", ".join(
        f"{k}:{v['file_size']}B" for k, v in report["renders"].items()))
    print(f"OVERALL: {'PASS' if report['pass'] else 'FAIL'}")
    print(f"report: {os.path.join(RES, 'gb_physics_verify.json')}")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())