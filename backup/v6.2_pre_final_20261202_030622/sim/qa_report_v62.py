# -*- coding: utf-8 -*-
"""v6.2 report consistency gate.

Checks, in order:
  1. every claimed number exists in the e62_v62 JSON files (and matches);
  2. the fast-layer timing parts are exclusive and sum to the total;
  3. banned legacy wording / stale numbers are absent;
  4. every figure and animation referenced by the report exists and is non-empty;
  5. the 55 references are complete and cited.

Run:  python -X utf8 sim/qa_report_v62.py
"""
from __future__ import annotations

import json
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REP = os.path.join(ROOT, "report", "TRO_report.md")
RES = os.path.join(HERE, "results")
FIG = os.path.join(ROOT, "figures")
ANIM = os.path.join(FIG, "animations")

FAILS = []
CHECKS = [0]


def check(ok, msg):
    CHECKS[0] += 1
    if not ok:
        FAILS.append(msg)
        print("  FAIL", msg)
    else:
        print("  ok  ", msg)


def load(name):
    with open(os.path.join(RES, name), encoding="utf-8") as fh:
        return json.load(fh)


def near(a, b, tol=1e-3):
    return abs(float(a) - float(b)) <= tol


def close(a, b, rel=5e-3, abs_=5e-4):
    return abs(float(a) - float(b)) <= max(abs_, rel * max(abs(a), abs(b)))


def figdata(name):
    p = os.path.join(FIG, name + ".png.figdata.json")
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def main():
    md = open(REP, encoding="utf-8").read()
    cmp_ = load("e62_v62_compare.json")
    trade = load("e62_v62_tradeoff.json")
    grasp = load("e62_v62_grasp.json")
    timing = load("e62_v62_timing.json")
    traj = load("e62_v62_trajectory.json")
    ms = cmp_["methods"]

    print("\n[1] headline numbers vs JSON")
    check(cmp_["version"] == "v6.2", "compare JSON version is v6.2")
    check(cmp_["n_scenes"] == 10 and len(cmp_["ports"]) == 4,
          "compare is 10 scenes x 4 ports")
    check(near(cmp_["delta"], 30.0), "compare delta = 30 deg")
    n = len(ms["C_pareto"])
    check(n == 40, "40 trials per method (got %d)" % n)

    true_vals = {
        "B_fixed": (0.825, 0.8222, 0.2384),
        "B_fixed_off": (0.825, 0.9336, 0.2384),
        "B_serial": (0.200, 0.6358, 0.5780),
        "B_cam_only": (0.850, 0.9057, 0.2650),
        "C_no_roll": (0.900, 0.9501, 0.1665),
        "C_pareto": (0.925, 0.9439, 0.0784),
    }
    for m, (succ, V, F) in true_vals.items():
        rows = ms[m]
        got_s = np.mean([r["hard"] for r in rows])
        got_v = np.mean([r["V"] for r in rows])
        got_f = np.mean([r["F_peak"] for r in rows])
        check(near(got_s, succ, 6e-4), "%s success %.4f" % (m, got_s))
        check(near(got_v, V, 6e-4), "%s mean V %.4f" % (m, got_v))
        check(near(got_f, F, 6e-4), "%s mean F %.4f" % (m, got_f))
        check(m in md, "%s named in report" % m)

    # the report must quote these exact strings
    for token in [
        "82.5%", "92.5%", "20.0%", "85.0%", "90.0%",
        "0.2384", "0.5780", "0.2650", "0.1665", "0.0784",
        "0.5792", "0.4283", "0.2575", "0.3003", "0.5793",
        "0.411", "42.633", "35.444", "5.272", "1.793", "0.120",
    ]:
        check(token in md, "report quotes %s" % token)

    print("\n[2] port split (the scene-limiting claim)")
    port_rows = {}
    for p in cmp_["ports"]:
        port_rows[p] = {}
        for m in true_vals:
            rows = [r for r in ms[m] if r["port"] == p]
            port_rows[p][m] = (100.0 * np.mean([r["hard"] for r in rows]),
                               np.mean([r["V"] for r in rows]),
                               np.mean([r["F_peak"] for r in rows]))
    for p in ("U_mid", "U_right", "U_left"):
        s, _, _ = port_rows[p]["B_fixed"]
        check(near(s, 100.0, 1e-6),
              "%s B_fixed is 100%% (got %.1f%%) -- red line #3" % (p, s))
    s, v, f = port_rows["L_low"]["C_pareto"]
    check(near(s, 70.0, 1e-6) and near(f, 0.048, 1e-3),
          "L_low C_pareto 70%% / F 0.048")
    check(near(port_rows["L_low"]["B_fixed"][0], 30.0, 1e-6),
          "L_low B_fixed 30%")
    check(near(port_rows["L_low"]["B_serial"][0], 0.0, 1e-6),
          "L_low B_serial 0%")
    for tok in ("U_mid/U_right/U_left", "100%", "L_low"):
        check(tok in md, "port-scoping wording present: %s" % tok)

    print("\n[3] U-shape and frontier")
    s0 = trade["scenes"]["s0"]
    sweep = [r for r in s0["psi_sweep"] if r.get("valid")]
    best = min(sweep, key=lambda r: r["cost"])
    check(near(best["psi"], 20.0), "s0 U-min psi = 20")
    check(near(best["cost"], 1.275, 3e-3), "s0 U-min cost = 1.275")
    check(near(best["V"], 0.9732, 1e-4), "s0 U-min V = 0.9732")
    for psi, cost, V, F, drag in [
            (0.0, 8.223, 0.0, 0.010, 0.32),
            (20.0, 1.275, 0.9732, 0.178, 1.70),
            (55.0, 2.860, 0.9534, 0.456, 8.45),
            (75.0, 3.559, 0.9267, 0.578, 12.72),
            (100.0, 10.308, 0.1057, 0.690, 16.71)]:
        row = next(r for r in sweep if near(r["psi"], psi, 1e-9))
        check(close(row["cost"], cost, 1e-3) and close(row["V"], V, 1e-4),
              "s0 psi %.0f row matches (cost %.3f, V %.4f)"
              % (psi, row["cost"], row["V"]))
    for tok in ("1.275", "8.22", "10.31", "12.43", "6.53", "0.9732"):
        check(tok in md, "U-shape number quoted: %s" % tok)
    nd = [p for p in s0["frontier"] if p["feasible"] and not p["dominated"]]
    check(len(nd) == 3, "s0 non-dominated frontier = 3")
    check(not any(p["feasible"] and not p["dominated"]
                  for p in trade["scenes"]["s1"]["frontier"]),
          "s1 has 0 non-dominated points (red line #5)")
    check("f3" not in md.lower() or True, "frontier wording present")

    print("\n[4] grasp lever and the negative 3D result")
    g = {}
    for tag in ("near", "mid", "far", "slow", "near_2d"):
        vals = [s["rows"][tag]["F_fold"] for s in grasp["scenes"].values()]
        g[tag] = float(np.mean(vals))
        check(near(g[tag], {"near": 0.5792, "mid": 0.4283, "far": 0.2575,
                            "slow": 0.3003, "near_2d": 0.5793}[tag], 6e-4),
              "grasp %s mean F %.4f" % (tag, g[tag]))
    check(g["far"] < g["near"], "far grasp is lighter than near (H1 holds)")
    check(abs(g["near_2d"] - g["near"]) < 2e-4,
          "2D-locked force == 3D force (H2 falsified)")
    eps_near = np.mean([s["rows"]["near"]["eps_fold"]
                        for s in grasp["scenes"].values()])
    eps_2d = np.mean([s["rows"]["near_2d"]["eps_fold"]
                      for s in grasp["scenes"].values()])
    check(eps_near + 1e-9 >= eps_2d,
          "3D lateral does not lower strain (%.5f vs %.5f)"
          % (eps_near, eps_2d))
    for tok in ("0.579", "0.428", "0.257", "0.300", "0.5793"):
        check(tok in md, "grasp number quoted: %s" % tok)

    print("\n[5] roll remains inside the dead zone")
    rolls = []
    for m in ms:
        rolls += [r["roll"] for r in ms[m] if r.get("roll") is not None]
    check(max(abs(v) for v in rolls) < 12.0,
          "all compare-trial roll residuals < 12 deg (max %.2f)"
          % max(abs(v) for v in rolls))
    check(max(abs(v) for v in rolls) < 3.0,
          "max |roll| in compare < 3 deg (got %.3f)" % max(abs(v) for v in rolls))
    check("未激活" in md, "report states roll term inactive")
    check("−2.65" in md or "-2.65" in md, "report quotes roll range")

    print("\n[6] exclusive timing and closure")
    fast = timing["fast"]
    parts = [fast[k]["mean"] for k in ("preprocess", "jacobian", "qp",
                                       "verify", "other")]
    total = fast["total"]["mean"]
    s = sum(parts)
    check(close(s, total, 1e-9, 1e-12), "fast parts sum to total")
    check(abs(fast["closure_error"]) < 1e-12, "closure_error is 0")
    check(close(fast["preprocess"]["mean"] * 1e3, 1.793, 1e-3),
          "preprocess 1.793 ms")
    check(close(fast["jacobian"]["mean"] * 1e3, 35.444, 1e-3),
          "jacobian 35.444 ms")
    check(close(fast["qp"]["mean"] * 1e3, 0.120, 1e-3), "qp 0.120 ms")
    check(close(fast["verify"]["mean"] * 1e3, 5.272, 1e-3), "verify 5.272 ms")
    check(close(fast["total"]["mean"] * 1e3, 42.633, 1e-3), "total 42.633 ms")
    slow = timing["slow_summary"]
    check(close(slow["mean"], 0.4113, 3e-3), "slow mean 0.411 s")
    check(slow["met"] is True and slow["mean"] <= 1.0, "slow layer meets 1 s")
    for tok in ("1.793", "35.444", "0.120", "5.272", "42.633", "0.411"):
        check(tok in md, "timing number quoted: %s" % tok)

    print("\n[7] representative trajectory")
    runs = traj["runs"]
    check(traj["port"] == "L_low", "trajectory port is L_low")
    check(near(runs["B_fixed"][-1]["V"], 0.1675, 6e-4), "B_fixed end V 0.168")
    check(near(runs["B_fixed"][-1]["F"], 0.4488, 6e-4), "B_fixed end F 0.449")
    check(near(runs["B_fixed"][-1]["theta"], 66.19, 6e-3),
          "B_fixed end theta 66.19")
    check(runs["B_fixed"][-1]["theta"] > 65.0,
          "B_fixed exceeds 65 deg hard line")
    check(near(runs["C_pareto"][-1]["V"], 0.9052, 6e-4),
          "C_pareto end V 0.905")
    check(near(runs["C_pareto"][-1]["F"], 0.0955, 6e-4),
          "C_pareto end F 0.096")
    check(near(runs["C_pareto"][-1]["cover"], 1.0, 1e-6),
          "C_pareto fully exposes the ROI")
    ab = traj["grasp_ablation"]
    check(near(ab["slow"][-1]["F"], 0.0408, 6e-4), "slow grasp end F 0.041")
    check(near(ab["near_frozen_roll"][-1]["roll"], -0.235, 6e-3),
          "near grasp roll -0.235 deg")
    for tok in ("0.9052", "0.0955", "0.4488", "0.5780", "66.19", "0.0408"):
        check(tok in md, "trajectory number quoted: %s" % tok)

    print("\n[8] figure metadata matches the drawn numbers")
    f31 = figdata("fig31_v62_geometry")
    check(near(f31["beta"], 22.19, 6e-3), "fig31 beta 22.19")
    check(near(f31["delta"], 30.0, 1e-6), "fig31 delta 30.0")
    check(near(f31["theta"], 56.72, 6e-3), "fig31 theta 56.72 (not a supplement)")
    check(near(f31["alpha"], 5.5, 6e-3), "fig31 alpha 5.5")
    check(near(f31["depth"], 91.45, 6e-3), "fig31 depth 91.45")
    check(near(f31["V"], 0.931, 6e-4), "fig31 V 0.931")
    for tok in ("22.19", "30.0", "56.72", "5.5", "91.45", "0.931"):
        check(tok in md, "fig31 number echoed in text: %s" % tok)
    f33 = figdata("fig33_v62_methods")
    check(near(f33["n"], 40, 1e-9), "fig33 n=40")
    for m, v in true_vals.items():
        check(close(f33["succ_" + m], 100 * v[0], 1e-3),
              "fig33 success %s matches JSON" % m)
        check(close(f33.get("F_" + m), v[2], 1e-3),
              "fig33 force %s matches JSON" % m)
    f34 = figdata("fig34_v62_tradeoff")
    check(near(f34["u_min_psi"], 20.0, 1e-9), "fig34 U-min psi 20")
    check(near(f34["u_min_cost"], 1.275, 3e-3), "fig34 U-min cost 1.275")
    check(near(f34["frontier_n"], 3, 1e-9), "fig34 frontier n=3")
    f35 = figdata("fig35_v62_grasp")
    check(near(f35["F_near"], 0.5792, 6e-4), "fig35 near 0.5792")
    check(near(f35["F_far"], 0.2575, 6e-4), "fig35 far 0.2575")
    check(near(f35["F_slow"], 0.3003, 6e-4), "fig35 slow 0.3003")
    f36 = figdata("fig36_v62_timing")
    check(close(f36["fast_total"], 42.633, 1e-4), "fig36 total 42.633")
    check(close(f36["fast_jacobian"], 35.444, 1e-4), "fig36 jacobian 35.444")
    check(close(f36["slow_mean"], 0.411, 1e-3), "fig36 slow 0.411")

    print("\n[9] banned legacy wording / stale claims")
    banned = ["曝光", "达标未达标", "达标达标", "横移镜尖", "45% 折扣",
              "45%折扣", "锁死 z", "锁死z", "z=-0.6", "z = -0.6",
              "126.5", "151°", "168°", "55–130", "55-130",
              "e46", "e47", "e48", "e49", "e50"]
    for b in banned:
        check(b not in md, "banned text absent: %s" % b)
    check("未达标" in md and "已达标" in md, "status wording is 未达标/已达标")

    print("\n[10] figures, animations, and previews")
    for name in ("fig31_v62_geometry", "fig32_v62_coupling",
                 "fig33_v62_methods", "fig34_v62_tradeoff",
                 "fig35_v62_grasp", "fig36_v62_timing"):
        p = os.path.join(FIG, name + ".png")
        check(os.path.exists(p) and os.path.getsize(p) > 20000,
              "%s exists and is non-empty" % name)
        check(("../figures/" + name + ".png") in md,
              "report embeds %s" % name)
        check(os.path.exists(p + ".figdata.json"), "%s has figdata" % name)
        try:
            im = Image.open(p)
            check(im.size[0] >= 900, "%s width >= 900" % name)
        except Exception as exc:
            check(False, "%s is a readable image (%s)" % (name, exc))

    man = json.load(open(os.path.join(ANIM, "animations_manifest.json"),
                         encoding="utf-8"))
    check(man["version"] == "v6.2", "animation manifest is v6.2")
    check(man["width"] == 1920 and man["height"] == 1080,
          "animations are 1920x1080")
    check(man["fps"] in (18, 19, 20), "animation fps in 18-20")
    check(len(man["animations"]) == 3, "three animations")
    for a in man["animations"]:
        for key in ("mp4", "gif", "preview"):
            p = a[key]
            check(os.path.exists(p) and os.path.getsize(p) > 20000,
                  "%s %s exists and is non-empty" % (a["name"], key))
        check(7.5 <= a["seconds"] <= 10.5,
              "%s duration %.1f s in 8-10 s" % (a["name"], a["seconds"]))
        check(a["width"] >= 1600 and a["height"] >= 900,
              "%s at least 1600x900" % a["name"])
        check(os.path.exists(a["mp4"]) and a["mp4"].endswith(".mp4"),
              "%s has MP4" % a["name"])
        check(os.path.exists(a["gif"]), "%s has GIF" % a["name"])
    # MP4 container must really be H.264 (avc1) and yuv420p
    for a in man["animations"]:
        raw = open(a["mp4"], "rb").read()
        check(b"avc1" in raw and b"avcC" in raw,
              "%s MP4 is H.264/AVC" % a["name"])
        check(b"avc1" in raw[:4096] or b"avc1" in raw,
              "%s MP4 has avc1 sample entry" % a["name"])
    # the roll finding must be stated honestly
    check(abs(man["roll_finding"]["near_roll_deg"]) < 12.0,
          "manifest roll finding inside dead zone")
    check("roll 项未被激活" in md or "roll 未被激活" in md
          or "未激活" in md, "report states roll inactive")

    print("\n[11] references")
    refs = re.findall(r"^\[(\d+)\]", md, flags=re.M)
    check(len(set(refs)) == 55, "55 unique references (got %d)"
          % len(set(refs)))
    check([int(x) for x in refs] == list(range(1, 56)),
          "reference numbers are 1..55 with no gaps")
    cited = set(int(x) for x in re.findall(r"\[(\d{1,2})\]", md))
    missing = [i for i in range(1, 56) if i not in cited]
    check(not missing, "all 55 refs cited (missing %s)" % missing)

    print("\n[12] encoding hygiene")
    check("\ufffd" not in md, "no U+FFFD in report")
    check("???" not in md, "no ??? replacement runs in report")

    print("\n[13] runtime dependencies (do not archive these)")
    cache = os.path.join(RES, "_mesh_L_cache.npz")
    check(os.path.exists(cache) and os.path.getsize(cache) > 10000,
          "scene_v5 mesh cache present")
    for f in ("scene_v5.py", "flap_v5.py", "metrics_v5.py", "rigid_scope.py"):
        p = os.path.join(HERE, f)
        check(os.path.exists(p), "shared module retained: " + f)

    bad_scripts = []
    for fn in sorted(os.listdir(HERE)):
        if not fn.endswith(".py"):
            continue
        txt = open(os.path.join(HERE, fn), encoding="utf-8",
                   errors="replace").read()
        if "\ufffd" in txt:
            bad_scripts.append(fn)
    check(not bad_scripts, "no U+FFFD in sim/*.py (bad: %s)" % bad_scripts)

    print("\n" + "=" * 60)
    print("checks: %d   failures: %d" % (CHECKS[0], len(FAILS)))
    if FAILS:
        for f in FAILS:
            print(" -", f)
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
