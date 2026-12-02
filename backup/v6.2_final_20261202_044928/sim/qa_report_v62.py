# -*- coding: utf-8 -*-
"""v6.2 report consistency gate (JSON-derived, no stale constants).

Checks:
  1. headline numbers recomputed from e62_v62_*.json and matched to the report;
  2. fast-layer timing parts exclusive and sum-closed;
  3. port split, mirror/insertion study, event rescue;
  4. banned legacy wording / stale numbers absent;
  5. figures 31-38, animations, previews exist, non-empty, encoded correctly;
  6. 55 references complete and cited;
  7. shared runtime modules retained.

Run:  python -X utf8 sim/qa_report_v62.py
"""
from __future__ import annotations

import json
import os
import re
import subprocess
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


def mean(rows, key):
    vals = [r[key] for r in rows if r.get(key) is not None]
    return float(np.mean(vals))


def figdata(name):
    p = os.path.join(FIG, name + ".png.figdata.json")
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def pct(x):
    return 100.0 * float(x)


def main():
    md = open(REP, encoding="utf-8").read()
    cmp_ = load("e62_v62_compare.json")
    trade = load("e62_v62_tradeoff.json")
    grasp = load("e62_v62_grasp.json")
    timing = load("e62_v62_timing.json")
    traj = load("e62_v62_trajectory.json")
    scope = load("e62_v62_scope.json")
    events = load("e62_v62_events.json")
    ms = cmp_["methods"]
    methods = ["B_fixed", "B_fixed_off", "B_serial", "B_cam_only",
               "C_no_roll", "C_pareto"]

    print("\n[1] compare: 40 trials/method, six methods")
    check(cmp_["version"] == "v6.2", "compare JSON version is v6.2")
    check(cmp_["n_scenes"] == 10 and len(cmp_["ports"]) == 4,
          "compare is 10 scenes x 4 ports")
    check(near(cmp_["delta"], 30.0), "compare delta = 30 deg")
    check(near(cmp_["kappa"], 1.0), "compare kappa = 1")
    for m in methods:
        check(m in ms and len(ms[m]) == 40,
              "%s has 40 trials (got %d)" % (m, len(ms.get(m, []))))

    print("\n[2] headline numbers recomputed from JSON and quoted")
    stats = {}
    for m in methods:
        rows = ms[m]
        succ = pct(np.mean([r["hard"] for r in rows]))
        v = mean(rows, "V")
        f = mean(rows, "F_peak")
        l = mean(rows, "L_trocar")
        stats[m] = (succ, v, f, l)
        check("%.1f%%" % succ in md, "%s success %.1f%% quoted" % (m, succ))
        check("%.4f" % v in md, "%s mean V %.4f quoted" % (m, v))
        check("%.4f" % f in md, "%s mean F %.4f quoted" % (m, f))
        check("%.2f" % l in md, "%s mean L %.2f quoted" % (m, l))

    print("\n[3] port split: scene-limiting claim")
    for p in cmp_["ports"]:
        for m in methods:
            rows = [r for r in ms[m] if r["port"] == p]
            s = pct(np.mean([r["hard"] for r in rows]))
            check("%.0f%%" % s in md,
                  "%s/%s %.0f%% quoted" % (p, m, s))
    for p in ("U_mid", "U_right", "U_left"):
        s = pct(np.mean([r["hard"] for r in ms["B_fixed"] if r["port"] == p]))
        check(near(s, 100.0, 1e-6),
              "%s B_fixed is 100%% (red line: fixed scope suffices)" % p)
    s_low = pct(np.mean([r["hard"] for r in ms["C_pareto"]
                         if r["port"] == "L_low"]))
    b_low = pct(np.mean([r["hard"] for r in ms["B_fixed"]
                         if r["port"] == "L_low"]))
    check(near(s_low, 70.0, 1e-6) and near(b_low, 30.0, 1e-6),
          "L_low C_pareto 70%% vs B_fixed 30%%")

    print("\n[4] tradeoff: U-min, frontier degradation")
    s0 = trade["scenes"]["s0"]
    sweep = [r for r in s0["psi_sweep"] if r.get("valid")]
    best = min(sweep, key=lambda r: r["cost"])
    check(near(best["psi"], 20.0), "s0 U-min psi = 20")
    check(near(best["cost"], 1.275, 3e-3), "s0 U-min cost = 1.275")
    check("%.3f" % best["cost"] in md, "s0 U-min cost quoted")
    check("%.4f" % best["V"] in md, "s0 U-min V quoted")
    for k in ("s0", "s1", "s2"):
        sc = trade["scenes"][k]
        sw = [r for r in sc["psi_sweep"] if r.get("valid")]
        b = min(sw, key=lambda r: r["cost"])
        tag = ("%.0f" % b["psi"], "%.3f" % b["cost"], "%.4f" % b["V"])
        for t in tag:
            check(t in md, "%s U-min token %s quoted" % (k, t))
        fe = [p for p in sc["frontier"] if p["feasible"]]
        nd = [p for p in fe if not p["dominated"]]
        print("    %s: frontier %d, feasible %d, nondominated %d"
              % (k, len(sc["frontier"]), len(fe), len(nd)))
    check(not any(p["feasible"] and not p["dominated"]
                  for p in trade["scenes"]["s1"]["frontier"]),
          "s1 has 0 non-dominated points (frontier degradation red line)")

    print("\n[5] grasp: lever holds, 3D lateral does not lower force")
    for tag in ("near", "mid", "far", "slow", "near_2d"):
        vals = [s["rows"][tag]["F_fold"] for s in grasp["scenes"].values()]
        avg = float(np.mean(vals))
        check(("%.3f" % avg in md) or ("%.4f" % avg in md),
              "grasp %s F %.4f quoted" % (tag, avg))
    fn = mean([s["rows"]["near"] for s in grasp["scenes"].values()], "F_fold")
    ff = mean([s["rows"]["far"] for s in grasp["scenes"].values()], "F_fold")
    f2 = mean([s["rows"]["near_2d"] for s in grasp["scenes"].values()], "F_fold")
    check(ff < fn, "far grasp lighter than near (lever holds)")
    check(abs(f2 - fn) / fn < 0.01,
          "2D-locked force within 1%% of 3D (lateral not a force win)")
    epsn = mean([s["rows"]["near"] for s in grasp["scenes"].values()],
                "eps_fold")
    eps2 = mean([s["rows"]["near_2d"] for s in grasp["scenes"].values()],
                "eps_fold")
    check(epsn + 1e-12 >= eps2, "3D lateral does not lower strain")

    print("\n[6] roll: inactive in feasible domain")
    rolls = [r["roll"] for m in methods for r in ms[m]
             if r.get("roll") is not None]
    hard_rolls = [r["roll"] for m in methods for r in ms[m]
                  if r["hard"] and r.get("roll") is not None]
    check(max(abs(v) for v in rolls) < 3.0,
          "all trial |roll| < 3 deg (max %.2f)" % max(abs(v) for v in rolls))
    check(max(abs(v) for v in hard_rolls) < 3.0,
          "successful-trial |roll| < 3 deg")
    roll_min_tokens = ("%.2f" % abs(min(hard_rolls)), "%.4f" % abs(min(hard_rolls)))
    roll_max_tokens = ("%.2f" % abs(max(hard_rolls)), "%.4f" % abs(max(hard_rolls)))
    check(any(t in md for t in roll_min_tokens),
          "successful roll min quoted")
    check(any(t in md for t in roll_max_tokens),
          "successful roll max quoted")
    check("未激活" in md, "report states roll inactive in feasible domain")
    sweep_bad = [r for r in sweep if r.get("valid")
                 and r.get("roll") is not None]
    extreme = [r for r in sweep_bad if abs(r["roll"]) > 60.0]
    check(bool(extreme), "failed-domain extremes exist in sweep (%d)" % len(extreme))

    print("\n[7] exclusive timing and closure")
    fast = timing["fast"]
    parts = [fast[k]["mean"] for k in ("preprocess", "jacobian", "qp",
                                       "verify", "other")]
    total = fast["total"]["mean"]
    check(close(sum(parts), total, 1e-9, 1e-12),
          "fast parts sum to total (%.6f s)" % sum(parts))
    check(abs(fast["closure_error"]) < 1e-12, "closure_error is 0")
    for k in ("preprocess", "jacobian", "qp", "verify", "other", "total"):
        val = 1000.0 * fast[k]["mean"]
        check("%.3f" % val in md or "%.2f" % val in md,
              "fast %s = %.3f ms quoted" % (k, val))
    slow = timing["slow_summary"]
    check(slow["met"] is True and slow["mean"] <= 1.0,
          "slow layer meets 1 s (%.4f s)" % slow["mean"])
    check("%.4f" % slow["mean"] in md, "slow mean quoted to 4 decimals")
    check("17 Hz" in md and "58.282" in md, "17 Hz / 58.282 ms stated")

    print("\n[8] trajectory + animation source numbers")
    runs = traj["runs"]
    check(traj["port"] == "L_low", "trajectory port is L_low")
    for name, key_v, key_f in (("B_fixed", "V", "F"),
                               ("B_serial", "V", "F"),
                               ("C_pareto", "V", "F")):
        q = runs[name][-1]
        check("%.4f" % q[key_v] in md,
              "%s end V %.4f quoted" % (name, q[key_v]))
        check("%.4f" % q[key_f] in md,
              "%s end F %.4f quoted" % (name, q[key_f]))
        check(len(q["x"]) == 8, "%s final state is 8-D" % name)
    for name in ("near", "slow", "near_frozen_roll"):
        q = traj["grasp_ablation"][name][-1]
        check("%.4f" % q["F"] in md,
              "ablation %s F %.4f quoted" % (name, q["F"]))

    print("\n[9] scope type and shaft insertion")
    for p in scope["ports"]:
        for dl in scope["deltas"]:
            rows = [s["ports"][p]["d%.0f" % dl] for s in scope["scenes"]]
            s = pct(np.mean([bool(r.get("hard")) for r in rows]))
            toks = ("%.1f%%" % s, "%.0f%%" % s)
            check(any(t in md for t in toks),
                  "scope %s/%.0f = %.1f%% quoted" % (p, dl, s))
    ins = scope["scenes"][0]["ports"]["U_mid"]["insertion_30"]
    lo, mid, hi = ins[0], ins[len(ins) // 2], ins[-1]
    for lab, q in (("lo", lo), ("mid", mid), ("hi", hi)):
        check("%.2f°" % q["theta"] in md,
              "insertion %s theta %.2f quoted" % (lab, q["theta"]))
        check("%.2f" % q["depth"] in md,
              "insertion %s depth %.2f quoted" % (lab, q["depth"]))
    spread_t = abs(hi["theta"] - lo["theta"])
    spread_d = abs(hi["depth"] - lo["depth"])
    check(spread_t > 2.0 and spread_d > 10.0,
          "insertion affects BOTH incidence (%.2f deg) and standoff (%.2f mm)"
          % (spread_t, spread_d))

    print("\n[10] event re-plan rescue")
    cases = {c["name"]: c for c in events["cases"] if not c.get("skipped")}
    check(len(cases) == 4, "four event cases (got %d)" % len(cases))
    trap = cases["trap_Uleft"]
    check(near(trap["local"]["V"], 0.0, 1e-9),
          "trap local V = 0 (zero-gradient trap)")
    check(trap["events"]["replans"] >= 1, "trap triggers at least one re-plan")
    check("%.4f" % trap["events"]["V"] in md, "trap rescue V quoted")
    for name, c in cases.items():
        check("%.4f" % c["local"]["V"] in md, "%s local V quoted" % name)
        check("%.4f" % c["events"]["V"] in md, "%s event V quoted" % name)
    others = [c for n, c in cases.items() if n != "trap_Uleft"]
    check(all(c["events"].get("replans", 0) == 0 for c in others),
          "other three cases do not re-plan (honest negative result)")

    print("\n[11] clearance: 0.5 mm hard, 2 mm advice only")
    rods = [r["clear_rod"] for m in methods for r in ms[m]
            if r.get("clear_rod") is not None]
    check(min(rods) >= 0.5, "no rod-tissue violation below 0.5 mm")
    check("%.3f" % min(rods) in md, "minimum rod clearance quoted")
    check("2 mm" in md and "0.5 mm" in md,
          "2 mm advice vs 0.5 mm hard line both stated")

    print("\n[12] C_pareto events and state reconstruction")
    for r in ms["C_pareto"]:
        check(len(r["x_final"]) == 8,
              "C_pareto x_final is 8-D (scene %d)" % r["scene"])
    check(sum(1 for r in ms["C_pareto"] if r["replans"] > 0) >= 1,
          "at least one C_pareto trial re-planned")

    print("\n[13] banned legacy wording and stale numbers")
    banned = ["曝光", "达标未达标", "达标达标", "横移镜尖", "45% 折扣",
              "45%折扣", "锁死 z", "锁死z", "z=-0.6", "z = -0.6",
              "126.5", "151°", "168°", "55–130", "55-130", "42.633",
              "0.411", "0.9439", "90.0%", "20.0%", "0.0784", "0.2384",
              "0.8222", "0.9501", "0.5792", "0.5793",
              "6 张证据图", "图 31–36", "五种方法", "5 个方法"]
    for b in banned:
        check(b not in md, "banned text absent: %s" % b)
    check("未达标" in md and "已达标" in md,
          "status wording is 未达标 / 已达标")
    check("17 Hz" in md and "23 Hz" not in md,
          "17 Hz stated; old 23 Hz claim removed")

    print("\n[14] figures 31-38 and figdata")
    figs = ["fig31_v62_geometry", "fig32_v62_coupling",
            "fig33_v62_methods", "fig34_v62_tradeoff",
            "fig35_v62_grasp", "fig36_v62_timing",
            "fig37_v62_scope", "fig38_v62_events"]
    for name in figs:
        p = os.path.join(FIG, name + ".png")
        check(os.path.exists(p) and os.path.getsize(p) > 20000,
              "%s exists and is non-empty" % name)
        check(("../figures/" + name + ".png") in md, "report embeds " + name)
        fd = figdata(name)
        check(fd.get("fig") == name, "%s figdata names itself" % name)
        im = Image.open(p)
        check(im.size[0] >= 900, "%s width >= 900" % name)
    f33 = figdata("fig33_v62_methods")
    for m in methods:
        check("%.1f" % stats[m][0] in (str(f33["succ_" + m]) + ".0")
              or close(float(f33["succ_" + m]), stats[m][0], 1e-6),
              "fig33 %s success matches JSON" % m)
        check(close(f33["F_" + m], stats[m][2], 1e-6),
              "fig33 %s force matches JSON" % m)
    f35 = figdata("fig35_v62_grasp")
    for tag in ("near", "mid", "far", "slow", "near_2d"):
        avg = mean([s["rows"][tag] for s in grasp["scenes"].values()], "F_fold")
        check(close(f35["F_" + tag], avg, 1e-4),
              "fig35 %s force matches JSON" % tag)
    f36 = figdata("fig36_v62_timing")
    for k in ("preprocess", "jacobian", "qp", "verify", "other", "total"):
        check(close(f36["fast_" + k], 1000 * fast[k]["mean"], 1e-3),
              "fig36 %s matches JSON" % k)
    check(close(f36["slow_mean"], slow["mean"], 1e-3),
          "fig36 slow matches JSON")
    f37 = figdata("fig37_v62_scope")
    for p in scope["ports"]:
        for dl in scope["deltas"]:
            rows = [s["ports"][p]["d%.0f" % dl] for s in scope["scenes"]]
            s = pct(np.mean([bool(r.get("hard")) for r in rows]))
            check(close(f37["succ_%s_%.0f" % (p, dl)], s, 1e-4),
                  "fig37 %s/%.0f matches JSON" % (p, dl))
    f38 = figdata("fig38_v62_events")
    for name, c in cases.items():
        check(close(f38["local_" + name], c["local"]["V"], 1e-6),
              "fig38 %s local matches JSON" % name)
        check(close(f38["events_" + name], c["events"]["V"], 1e-6),
              "fig38 %s events matches JSON" % name)

    print("\n[15] animations: files, size, duration, H.264/yuv420p")
    man = json.load(open(os.path.join(ANIM, "animations_manifest.json"),
                         encoding="utf-8"))
    check(man["version"] == "v6.2", "animation manifest is v6.2")
    check(man["width"] == 1920 and man["height"] == 1080,
          "animations are 1920x1080")
    check(18 <= man["fps"] <= 20, "animation fps in 18-20")
    check(len(man["animations"]) == 3, "three animations")
    for a in man["animations"]:
        for key in ("mp4", "gif", "preview"):
            p = a[key]
            check(os.path.exists(p) and os.path.getsize(p) > 20000,
                  "%s %s exists and is non-empty" % (a["name"], key))
        check(8.0 <= a["seconds"] <= 10.5,
              "%s duration %.1f s in 8-10 s" % (a["name"], a["seconds"]))
        raw = open(a["mp4"], "rb").read()
        check(b"avc1" in raw and b"avcC" in raw,
              "%s MP4 is H.264/AVC" % a["name"])
    check(abs(man["roll_finding"]["near_roll_deg"]) < 12.0
          and abs(man["roll_finding"]["slow_roll_deg"]) < 12.0,
          "manifest roll finding inside dead zone")
    check("roll 项未被激活" in md or "roll 未被激活" in md,
          "report states roll inactive")

    print("\n[16] references")
    refs = re.findall(r"^\[(\d+)\]", md, flags=re.M)
    check(len(set(refs)) == 55,
          "55 unique references (got %d)" % len(set(refs)))
    check([int(x) for x in refs] == list(range(1, 56)),
          "reference numbers are 1..55 with no gaps")
    cited = set(int(x) for x in re.findall(r"\[(\d{1,2})\]", md))
    missing = [i for i in range(1, 56) if i not in cited]
    check(not missing, "all 55 refs cited (missing %s)" % missing)

    print("\n[17] encoding hygiene and retained runtime modules")
    check("\ufffd" not in md, "no U+FFFD in report")
    check("???" not in md, "no ??? replacement runs in report")
    bad = []
    for fn in sorted(os.listdir(HERE)):
        if fn.endswith(".py"):
            txt = open(os.path.join(HERE, fn), encoding="utf-8",
                       errors="replace").read()
            if "\ufffd" in txt:
                bad.append(fn)
    check(not bad, "no U+FFFD in sim/*.py (%s)" % bad)
    cache = os.path.join(RES, "_mesh_L_cache.npz")
    check(os.path.exists(cache) and os.path.getsize(cache) > 10000,
          "scene_v5 mesh cache present")
    for f in ("scene_v5.py", "flap_v5.py", "metrics_v5.py", "rigid_scope.py"):
        check(os.path.exists(os.path.join(HERE, f)),
              "shared module retained: " + f)

    print("\n" + "=" * 60)
    print("checks: %d   failures: %d" % (CHECKS[0], len(FAILS)))
    if FAILS:
        for f in FAILS:
            print(" -", f)
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
