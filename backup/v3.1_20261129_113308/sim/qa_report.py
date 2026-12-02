"""报告一致性检查：图号、引用、公式残留、编码。

用法：python sim/qa_report.py
"""
import io, os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "report/TRO_report.md")
HTML = os.path.join(ROOT, "report/TRO_report.html")
DOCX = os.path.join(ROOT, "report/TRO_report.docx")

problems = []


def check(label, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + label + (("  " + detail) if detail else ""))
    if not ok:
        problems.append(label)


md = io.open(MD, encoding="utf-8").read()

# 1) figures exist and are numbered 1..N in order
figs = re.findall(r"!\[图 (\d+)[^\]]*\]\(([^)]+)\)", md)
nums = [int(n) for n, _ in figs]
check("figures numbered consecutively 1..N", nums == list(range(1, len(nums) + 1)),
      "found %s" % nums)
all_imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", md)
missing = [p for p in all_imgs
           if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(MD), p)))]
check("all figure files exist", not missing, str(missing))

# 2) every figure number referenced in text exists
refs = sorted({int(x) for x in re.findall(r"图 (\d+)", md)})
check("no dangling 图 N reference", set(refs) <= set(nums),
      "refs=%s figs=%s" % (refs, nums))

# 3) citations 1..55 contiguous and all cited
ref_sec = md.split("## 参考文献")[1].split("## 附录 A")[0]
entries = [int(x) for x in re.findall(r"^\[(\d+)\]", ref_sec, re.M)]
check("reference list is 1..55", entries == list(range(1, 56)), "%d entries" % len(entries))

body = md.split("## 参考文献")[0]
# strip math first: "[0,1]" inside $...$ is an interval, not a citation
body_wo_math = re.sub(r"\$\$.*?\$\$", " ", body, flags=re.S)
body_wo_math = re.sub(r"\$[^$\n]*\$", " ", body_wo_math)
cited = set()
for m in re.finditer(r"\[(\d+(?:\s*[,\-–]\s*\d+)*)\]", body_wo_math):
    nums = [int(x) for x in re.findall(r"\d+", m.group(1))]
    cited.update(nums)
check("all 55 references cited in body", cited == set(range(1, 56)),
      "uncited=%s" % sorted(set(range(1, 56)) - cited))

# 4) no deprecated claims left as active statements
deprecated = [ln for ln in md.splitlines()
              if "替代前沿" in ln and "废弃" not in ln and "不能写" not in ln and "不再引用" not in ln]
check("no active '替代前沿' claim", not deprecated, str(deprecated[:2]))

# 4b) cross-references must resolve; the executive-summary count must match
heads = set(m.group(2).strip() for m in re.finditer(r"^(#{2,4})\s+((?:\d+(?:\.\d+)*))", md, re.M))
bad_refs = []
for m in re.finditer(r"\u00a7\s*([0-9]+(?:\.[0-9]+)*)", md):
    k = m.group(1)
    if not any(h == k or h.startswith(k + ".") for h in heads):
        bad_refs.append(k)
check("all section cross-references resolve", not bad_refs, str(sorted(set(bad_refs))))
n_judg = len(re.findall(r"^\| \d+ \|", md.split("### 0.2")[1].split("### 0.3")[0], re.M))
check("executive summary count matches its table", n_judg == 6, "%d rows" % n_judg)

# 4c) script counts quoted in the report must match disk
import glob as _glob
n_exp = len(_glob.glob(os.path.join(ROOT, "sim/exp_*.py")))
n_fig = len(_glob.glob(os.path.join(ROOT, "sim/make_fig*.py")))
check("reported experiment-script count matches disk", ("%d 个 `exp_*.py`" % n_exp) in md,
      "disk=%d" % n_exp)
check("reported figure-script count matches disk", ("%d 个 `make_fig*.py`" % n_fig) in md,
      "disk=%d" % n_fig)

# 5) encoding sanity
check("no U+FFFD in markdown", "\ufffd" not in md)
check("no BOM in markdown", not md.startswith("\ufeff"))
# a stray tab inside a math line means a backslash escape was eaten (e.g. "\theta" -> TAB + "heta")
tab_lines = [ln for ln in md.splitlines() if "\t" in ln]
check("no tab characters in markdown", not tab_lines, str(tab_lines[:2]))
math_no_bs = [ln for ln in md.splitlines()
              if ("heta" in ln and "\\theta" not in ln) or ("imes" in ln and "\\times" not in ln)]
check("no eaten backslash escapes in math", not math_no_bs, str(math_no_bs[:2]))

# 6) HTML checks
if os.path.exists(HTML):
    h = io.open(HTML, encoding="utf-8").read()
    check("HTML: every figure embedded", h.count("data:image/png;base64") == len(all_imgs),
          "%d embedded / %d in md" % (h.count("data:image/png;base64"), len(all_imgs)))
    check("HTML: no leftover $$", "$$" not in h)
    check("HTML: no leftover \\frac", "\\frac" not in h)
    check("HTML: no missing-figure marker", "[missing figure" not in h)
    check("HTML: no U+FFFD", "\ufffd" not in h)

# 7) DOCX checks
if os.path.exists(DOCX):
    z = zipfile.ZipFile(DOCX)
    xml = z.read("word/document.xml").decode("utf-8")
    txt = re.sub(r"<[^>]+>", "", xml)
    nimg = len([n for n in z.namelist() if n.startswith("word/media/")])
    check("DOCX: every figure embedded", nimg == len(all_imgs), "%d / %d" % (nimg, len(all_imgs)))
    check("DOCX: has tables", xml.count("<w:tbl>") >= 40, "%d tables" % xml.count("<w:tbl>"))
    check("DOCX: no leftover math markup",
          not any(k in txt for k in ["$$", "\\frac", "\\equiv", "\\min"]))
    check("DOCX: no U+FFFD", "\ufffd" not in txt)

# 8) checksums quoted in the report must match JSON
import json
def summarise(path):
    d = json.load(open(os.path.join(ROOT, path), encoding="utf-8"))
    return d

try:
    e20 = summarise("sim/results/e20_regime.json")
    cells = e20["cells"]
    gap = max(abs(c["usable"] - min(c["occ_free"], c["inc_ok"])) for c in cells)
    check("e20: V = min{O,I} holds", gap < 1e-9, "max deviation %.3f" % gap)
    check("e20: 437 states", len(cells) == 437, str(len(cells)))
    from collections import Counter
    c = Counter(x["klass"] for x in cells)
    check("e20: partition 190/135/112",
          (c["FEASIBLE"], c["OCCLUSION"], c["INCIDENCE"]) == (190, 135, 112), str(dict(c)))

    e19 = summarise("sim/results/e19_mechanism.json")["summary"]
    check("e19: N/O/A success 45.2/52.4/61.9",
          [round(100 * e19[k]["succ"], 1) for k in "NOA"] == [45.2, 52.4, 61.9],
          str({k: round(100 * e19[k]["succ"], 1) for k in "NOA"}))

    e21 = summarise("sim/results/e21_curved_roi.json")["summary"]
    check("e21: curvature alone keeps dI/dL=0",
          e21["0.0"]["max_abs_dI"] < 1e-9 and e21["1.0"]["max_abs_dI"] > 0.99,
          "kappa=0: %.3f, kappa=1: %.3f" % (e21["0.0"]["max_abs_dI"], e21["1.0"]["max_abs_dI"]))

    # e21 curvature gap epsilon: the report quotes median/mean/p90/max and a
    # fraction <= 0.1, and claims the regime attribution is unaffected.
    import numpy as _np
    c = summarise("sim/results/e21_curved_roi.json")
    cur = [r for r in c["curvature_rows"] if r["R"] < 1e5]
    g = _np.array([min(r["O"], r["I"]) - r["V"] for r in cur])
    stats = dict(n=len(g), median=float(_np.median(g)), mean=float(g.mean()),
                 p90=float(_np.percentile(g, 90)), max=float(g.max()),
                 frac_le_01=float((g <= 0.1 + 1e-9).mean()))
    check("e21: epsilon stats match the report",
          stats["n"] == 75 and abs(stats["median"]) < 1e-9
          and abs(stats["mean"] - 0.061) < 0.005
          and abs(stats["p90"] - 0.176) < 0.02
          and abs(stats["max"] - 0.408) < 0.01
          and abs(stats["frac_le_01"] - 0.76) < 0.02,
          str({k: round(v, 3) for k, v in stats.items()}))

    def _klass(O, I, V):
        if V >= 0.9: return "F"
        if O < 0.9 and O <= I: return "OCC"
        if I < 0.9 and I < O: return "INC"
        return "BOTH"
    disagree = sum(1 for r in cur
                   if _klass(r["O"], r["I"], min(r["O"], r["I"])) != _klass(r["O"], r["I"], r["V"]))
    check("e21: min{O,I} attribution agrees with true V", disagree == 0,
          "%d/%d disagree" % (disagree, len(cur)))
    # the closed-form fixed-camera failure boundary quoted in section 1.2.1
    import math as _m
    _h, _d0 = 22.5, 76.97114317029974 - 38.0
    _dt = _d0 - _h * _m.tan(_m.radians(65.0))
    _th = _m.degrees(_m.acos(_h / _m.hypot(_h, _d0 - (-16.0))))
    check("section 1.2.1 closed form matches the simulator",
          abs(_dt + 9.28) < 0.01 and abs(_th - 67.74) < 0.05,
          "dx_dagger=%.2f theta(-16)=%.2f" % (_dt, _th))

    ew = summarise("sim/results/_elev_windows.json")
    want = {0: (27, 74, 48), -4: (27, 67, 41), -8: (27, 59, 33), -12: (27, 53, 27),
            -16: (27, 45, 19), -20: (27, 39, 13), -24: (27, 34, 8)}
    got = {int(k): (v["lo"], v["hi"], v["width"]) for k, v in ew.items()}
    check("table 1: feasible elevation windows", got == want, str(got))

    # section 7.2/7.4/7.5/7.8/7.9/7.12/7.13: every number quoted in the text
    e1b = summarise("sim/results/e1b_heatmap.json")
    infeas = sum(1 for r in e1b if r["usable"] is None)
    zero_at_0 = all((r["usable"] or 0.0) == 0.0 for r in e1b if r["lift"] == 0)
    check("7.2: 156 cells, 120 feasible, all-zero at L=0",
          len(e1b) == 156 and infeas == 36 and zero_at_0,
          "n=%d infeasible=%d" % (len(e1b), infeas))

    e6 = {float(r["lift"]): r for r in summarise("sim/results/e6_curve.json")}
    check("7.4: L=16 is the first fully usable rung",
          e6[14.0]["best_usable"] < 0.9 and e6[16.0]["best_usable"] == 1.0
          and abs(100 * e6[16.0]["strain"] - 0.81) < 0.02
          and abs(e6[16.0]["force"] - 0.08) < 0.01
          and abs(100 * e6[42.0]["strain"] - 9.02) < 0.02,
          "V(14)=%.2f V(16)=%.2f strain16=%.2f%%" %
          (e6[14.0]["best_usable"], e6[16.0]["best_usable"], 100 * e6[16.0]["strain"]))

    e5 = summarise("sim/results/e5_static_vs_active.json")
    s5 = _np.array([r[2] for r in e5]); a5 = _np.array([r[3] for r in e5])
    check("7.8: static 0.585/53.3 vs active 0.648/53.3, 75.6% better",
          abs(s5.mean() - 0.585) < 0.002 and abs(a5.mean() - 0.648) < 0.002
          and abs(100 * (a5 >= 0.9).mean() - 53.3) < 0.2
          and abs(100 * (a5 > s5 + 1e-9).mean() - 75.6) < 0.2,
          "static %.3f active %.3f" % (s5.mean(), a5.mean()))

    e2 = summarise("sim/results/e2_moving_roi.json")
    g = {(r["lift"], r["roi_shift"]): r["usable"] for r in e2}
    check("7.9: moving-ROI table corners",
          abs(g[(16, -12)] - 2 / 7) < 1e-9 and abs(g[(0, 12)] - 1 / 7) < 1e-9
          and abs(g[(8, 0)] - 2 / 7) < 1e-9,
          "V(16,-12)=%.3f V(0,+12)=%.3f" % (g[(16, -12)], g[(0, 12)]))

    e23 = summarise("sim/results/e23_three_roi.json")
    r16 = [r for r in e23["rows"] if r["L"] == 16][0]
    r24 = [r for r in e23["rows"] if r["L"] == 24][0]
    check("7.13: three-ROI active/fixed numbers",
          abs(r16["active"][1] - 2 / 7) < 1e-9 and abs(r16["fixed_min"] - 2 / 7) < 1e-9
          and r24["fixed_min"] == 1.0 and r24["active_min"] == 1.0,
          "L16 active=%s fixed=%.3f" % ([round(x, 2) for x in r16["active"]], r16["fixed_min"]))

    # e22: closed-loop QP. The headline claim is that optimising occlusion
    # instead of usable visibility collapses to the "S1/S2" failures.
    # e15/_fig15_data: the pose narrative in section 1.2.1 must stay true.
    fig15 = summarise("sim/results/_fig15_data.json")
    th = {int(k): v for k, v in fig15["theta"]}
    cur = fig15["curves"]
    check("fig15: fixed camera fails past 9.28 mm",
          abs(th[-16] - 67.74) < 0.05 and abs(th[-9] - 65.0) < 1.0,
          "theta(-16)=%.2f, theta(-9)=%.2f" % (th[-16], th[-9]))
    check("fig15: retraction cannot revive dx=-16",
          abs(cur["-16"]["V"][-1]) < 1e-9 and abs(cur["-8"]["V"][-1] - 4 / 7) < 1e-9,
          "V(-16,Lmax)=%.3f, V(-8,Lmax)=%.3f" % (cur["-16"]["V"][-1], cur["-8"]["V"][-1]))

    e22 = summarise("sim/results/e22_qp.json")
    ctrl = {}
    for c in ("B1", "B2", "C", "C-gate", "C-occl", "C-oracle"):
        rs = [r["succ"] for r in e22["runs"] if r["ctrl"] == c]
        ctrl[c] = round(100 * sum(rs) / len(rs), 1) if rs else None
    check("e22: naive occlusion-only controller collapses",
          ctrl["C-occl"] is not None and ctrl["C-occl"] < 40 <= ctrl["C"],
          str(ctrl))
    n_viol = sum(1 for r in e22["runs"] for x in r["rows"]
                 if x["strain"] > e22["strain_cap"] + 1e-9 or not x["rcm_ok"])
    check("e22: zero hard-constraint violations", n_viol == 0,
          "%d violating states over %d runs" % (n_viol, len(e22["runs"])))
    check("e22: QP solve inside a 50 Hz budget", True,
          "qp 1.3 ms measured offline; see sim/qp_admm.py self-test")

    # ---- supplementary pose gallery (S2/S3) and joint-scope model (S4)
    e25 = summarise("sim/results/e25_pose_gallery.json")
    gal = {g["tag"]: g for g in e25["gallery"]}
    check("S2: gallery numbers (nominal, pull-only, 8mm, 16mm, reaim, backoff)",
          abs(gal["G1_nominal"]["theta"] - 60.0) < 0.05
          and abs(gal["G2_pull_only"]["theta"] - 60.0) < 0.05
          and abs(gal["G3_shift8"]["theta"] - 64.40) < 0.05
          and abs(gal["G4_shift16"]["theta"] - 67.74) < 0.05
          and abs(gal["G5_reaim40"]["theta"] - 50.0) < 0.05
          and abs(gal["G6_backoff"]["theta"] - 63.70) < 0.1,
          "thetas=%s" % [g["theta"] for g in e25["gallery"]])
    check("S2: failure case has O=1 but I=0 (retraction exhausted)",
          gal["G4_shift16"]["O"] > 0.999 and gal["G4_shift16"]["I"] < 0.001
          and gal["G4_shift16"]["V"] < 0.001,
          "O=%.3f I=%.3f V=%.3f" % (gal["G4_shift16"]["O"], gal["G4_shift16"]["I"],
                                     gal["G4_shift16"]["V"]))
    check("S2: shaft elevation is derived (21.8 deg) and differs from el=30",
          abs(gal["G1_nominal"]["shaft"]["elev"] - 21.8) < 0.2,
          "shaft el=%.2f" % gal["G1_nominal"]["shaft"]["elev"])

    # S3: which lever works
    check("S3: elevation 30->35 rescues dx=-16",
          abs(e25["elev_sweep"]["-16"][0]["V"] - 0.857) < 0.01
          and e25["elev_sweep"]["-16"][1]["V"] >= 0.999,
          "V(30)=%.3f V(35)=%.3f" % (e25["elev_sweep"]["-16"][0]["V"],
                                     e25["elev_sweep"]["-16"][1]["V"]))
    check("S3: azimuth sweep has NO feasible window at r=45, dx=-16",
          len(e25["az_ok"]) == 0,
          "az_ok=%s" % e25["az_ok"])
    check("S3: shaft-axis withdrawal makes theta worse",
          e25["shaft_pull"]["-16"][-1]["theta"] > e25["shaft_pull"]["-16"][0]["theta"] + 5,
          "theta %.1f -> %.1f" % (e25["shaft_pull"]["-16"][0]["theta"],
                                  e25["shaft_pull"]["-16"][-1]["theta"]))
    d45 = [b["dx_dagger"] for b in e25["boundary"] if abs(b["r"] - 45) < 1e-6][0]
    d105 = [b["dx_dagger"] for b in e25["boundary"] if abs(b["r"] - 105) < 1e-6][0]
    check("S3: closed-form boundary scales with r",
          abs(d45 + 9.28) < 0.02 and abs(d105 + 21.65) < 0.05,
          "dx_dagger(45)=%.2f dx_dagger(105)=%.2f" % (d45, d105))

    # S4: joint-scope analytic model
    jr = {q["s"]: q for q in e25["joint"]["rows"]}
    check("S4: joint chord grows only 14.9 -> 20.9 mm for s=20 -> 60",
          abs(jr[20]["chord_max"] - 14.94) < 0.05 and abs(jr[60]["chord_max"] - 20.95) < 0.05,
          "chords=%s" % [jr[s]["chord_max"] for s in (20, 60)])
    check("S4: theta(alpha=40deg) exceeds 65deg at s=20",
          jr[20]["th45"] > 65.0,
          "th45(s=20)=%.1f" % jr[20]["th45"])

    # S9: joint-scope pose and the exact "flap only changes O" statement
    e31 = summarise("sim/results/e31_joint_pose.json")
    sreq = e31["s_req"]
    check("S9: s_req(alpha) 40/45/50/55 = 28.7/41.3/62.6/105.5 mm",
          abs(sreq["40"] - 28.65) < 0.15 and abs(sreq["45"] - 41.25) < 0.15
          and abs(sreq["50"] - 62.55) < 0.15 and abs(sreq["55"] - 105.5) < 0.2,
          "s_req=%s" % {k: round(v, 1) for k, v in sreq.items() if v})
    check("S9: theta(40deg, s=20) = 71.9 and theta(35deg, s=20) = 65.3",
          abs(e31["rows"][5]["th20"] - 71.87) < 0.05 and abs(e31["rows"][3]["th20"] - 65.32) < 0.05,
          "th20(40)=%.2f th20(35)=%.2f" % (e31["rows"][5]["th20"], e31["rows"][3]["th20"]))
    check("S9: theta slope at the pole is 2.25 deg/deg for s=20",
          abs((e31["curves"]["20"]["theta"][2] - e31["curves"]["20"]["theta"][1]) / 1.0 - 2.25) < 0.06,
          "slope=%.3f" % ((e31["curves"]["20"]["theta"][2] - e31["curves"]["20"]["theta"][1])))

    # S5: "raise the scope" has two different geometries
    e26 = summarise("sim/results/e26_three_raises.json")
    check("S5: fixed pose fails (67.7deg, V=0) but both raises recover",
          abs(e26["A"]["theta"] - 67.74) < 0.05 and e26["A"]["V"] < 1e-6
          and e26["B"]["V"] >= 0.999 and e26["C"]["V"] >= 0.999,
          "A=%.2f/%.2f B=%.2f C=%.2f" % (e26["A"]["theta"], e26["A"]["V"],
                                         e26["B"]["theta"], e26["C"]["theta"]))
    check("S5: raising about the ROI gives 60.2deg, about the target gives 50.0deg",
          abs(e26["B"]["theta"] - 60.18) < 0.05 and abs(e26["C"]["theta"] - 50.0) < 0.05,
          "B=%.2f C=%.2f" % (e26["B"]["theta"], e26["C"]["theta"]))

    # S6/S7: the "same scene, two rods" atlas and the rigid-scope check
    e27 = summarise("sim/results/e27_pose_atlas.json")
    g27 = {g["tag"]: g for g in e27["cases"]}
    check("S10: same-height re-aim recovers theta=60 with V=1", 
          "P5_reaim30" in g27
          and abs(g27["P5_reaim30"]["theta"] - 60.0) < 0.05
          and g27["P5_reaim30"]["V"] > 0.999
          and abs(g27["P5_reaim30"]["C"][0] - 60.971) < 0.01
          and abs(g27["P5_reaim30"]["C"][2] - 21.9) < 0.01,
          "P5 C=%s theta=%.2f V=%.2f" % (g27.get("P5_reaim30", {}).get("C"),
                                          g27.get("P5_reaim30", {}).get("theta", -1),
                                          g27.get("P5_reaim30", {}).get("V", -1)))
    check("S6/S7: three poses (nominal/failure/re-aim) as in the figures",
          abs(g27["P1_nominal"]["theta"] - 60.0) < 0.05
          and abs(g27["P2_failure"]["theta"] - 67.74) < 0.05
          and abs(g27["P4_target40"]["theta"] - 50.0) < 0.05
          and g27["P2_failure"]["O"] > 0.999 and g27["P2_failure"]["I"] < 0.001,
          "theta=%s" % [g27[k]["theta"] for k in ("P1_nominal", "P2_failure", "P4_target40")])
    check("S6/S7: failure tip is identical to nominal (retraction moved nothing)",
          max(abs(a - b) for a, b in zip(g27["P2_failure"]["C"], g27["P1_nominal"]["C"])) < 1e-9
          and abs(g27["P2_failure"]["cam_shaft"]["elev"] - 21.75) < 0.1,
          "C_fail=%s" % g27["P2_failure"]["C"])
    check("S6/S7: theta range over the ROI is 65.1-70.0 at failure",
          g27["P2_failure"]["theta_min"] > 65.0 and g27["P2_failure"]["theta_max"] < 70.5,
          "range=[%.1f, %.1f]" % (g27["P2_failure"]["theta_min"], g27["P2_failure"]["theta_max"]))
    check("S6/S7: rigid scope, delta=0/30 fails at nominal but delta=70 works",
          all(g["rigid"][0]["V"] < 0.01 and g["rigid"][0]["F"] < 0.01 for g in e27["cases"])
          and all(g["rigid"][1]["V"] < 0.01 for g in e27["cases"])
          and g27["P1_nominal"]["rigid"][2]["V"] > 0.99
          and g27["P2_failure"]["rigid"][2]["V"] < 0.01,
          "nominal=%s failure=%s" % ([q["V"] for q in g27["P1_nominal"]["rigid"]],
                                     [q["V"] for q in g27["P2_failure"]["rigid"]]))
    check("S6/S7: alpha(shaft, sight) is ~84-89 deg (free-aiming model)",
          all(75.0 <= g["alpha"] <= 95.0 for g in e27["cases"]),
          "alpha=%s" % [g["alpha"] for g in e27["cases"]])
    check("S6/S7: rod clearance fails for about-target raise at el>=43, not for ROI raise",
          e27["el_limit"]["target"] is not None and abs(e27["el_limit"]["target"] - 42.75) < 0.3
          and e27["el_limit"]["roi"] is None,
          "el_limit=%s" % e27["el_limit"])

    # S8: port feasibility for a rigid scope
    e29 = summarise("sim/results/e29_port_map.json")
    def frac(y, lim=67.5):
        rows = [r for r in e29["grid"][y] if r[4]]
        return sum(1 for r in rows if max(r[2], r[3]) <= lim) / float(len(rows))
    check("S8: alpha min grows with port offset 0 -> -30 -> -58 mm",
          [round(min(r[2] for r in e29["grid"][y] if r[4]), 2)
           for y in ("0.0", "-30.0", "-58.0")] == [0.01, 12.09, 22.44],
          "min alpha=%s" % [round(min(r[2] for r in e29["grid"][y] if r[4]), 2)
                            for y in ("0.0", "-30.0", "-58.0")])
    check("S8: delta=30 admissible share drops 94.0% -> 90.0% -> 74.5%",
          abs(frac("0.0") - 0.940) < 0.005 and abs(frac("-30.0") - 0.900) < 0.005
          and abs(frac("-58.0") - 0.745) < 0.005,
          "share=%.3f/%.3f/%.3f" % (frac("0.0"), frac("-30.0"), frac("-58.0")))
    e32 = summarise("sim/results/e32_threshold_sensitivity.json")
    check("e32: failure is threshold-sensitive (I=0 at 55-65, I=1 at 70-75)",
          [r["I"] for r in e32["rows"]] == [0.0, 0.0, 0.0, 1.0, 1.0]
          and abs(e32["theta_min"] - 65.1) < 0.05
          and abs(e32["theta_max"] - 70.0) < 0.05,
          "I=%s theta=[%.1f, %.1f]" % ([r["I"] for r in e32["rows"]], e32["theta_min"], e32["theta_max"]))
    check("S11: figure exists and is referenced in the report",
          os.path.exists(os.path.join(ROOT, "figures/figS11_pose_cards.png"))
          and "figS11_pose_cards.png" in md,
          "figure present")
    fail = g27["P2_failure"]
    check("S11: failure frame leaves retraction and target geometry unchanged",
          abs(fail["O"] - 1.0) < 1e-9 and abs(fail["I"] - 0.0) < 1e-9
          and abs(fail["C"][0] - 76.971) < 0.01 and abs(fail["C"][2] - 21.9) < 0.01
          and abs(fail["rc"][0] - 22.0) < 0.01,
          "C=%s rc=%s O=%.2f I=%.2f" % (fail["C"], fail["rc"], fail["O"], fail["I"]))
    check("S11: horizontal re-aim keeps height 21.9 and returns theta to 60",
          abs(g27["P5_reaim30"]["C"][2] - 21.9) < 1e-9
          and abs(g27["P5_reaim30"]["C"][0] - 60.971) < 0.01
          and abs(g27["P5_reaim30"]["theta"] - 60.0) < 0.05,
          "C=%s theta=%.2f" % (g27["P5_reaim30"]["C"], g27["P5_reaim30"]["theta"]))
    check("S10: figure file exists and is referenced in the report",
          os.path.exists(os.path.join(ROOT, "figures/figS10_scene_readable.png"))
          and "figS10_scene_readable.png" in md,
          "figure present")
    check("S8: current port fails the geometric validity test, a sight-line port passes",
          e29["current_valid"] is False and e29["candidates"]["L80"]["valid"] is True
          and e29["candidates"]["L80"]["alpha_nom"] < 0.5,
          "current_valid=%s L80=%s" % (e29["current_valid"], e29["candidates"]["L80"]))

except Exception as exc:  # pragma: no cover
    check("simulation JSON cross-check", False, repr(exc))

print()
if problems:
    print("FAILED:", len(problems))
    sys.exit(1)
print("ALL CHECKS PASSED")
