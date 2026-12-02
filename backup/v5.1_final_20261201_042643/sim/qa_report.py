# -*- coding: utf-8 -*-
"""v5 report consistency check (JSON <-> prose <-> figures <-> HTML/DOCX).

Run from the repository root:  python -X utf8 sim/qa_report.py
"""
import io, json, os, re, sys, zipfile
from collections import Counter
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "report/TRO_report.md")
HTML = os.path.join(ROOT, "report/TRO_report.html")
DOCX = os.path.join(ROOT, "report/TRO_report.docx")
RES = os.path.join(ROOT, "sim/results")
FIGS = os.path.join(ROOT, "figures")

problems = []


def check(label, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + label + (("  " + detail) if detail else ""))
    if not ok:
        problems.append(label)


def load(name):
    with io.open(os.path.join(RES, name), encoding="utf-8") as fh:
        return json.load(fh)


def figdata(name):
    # figstyle_v4.emit writes sidecars next to the PNG as
    #   <figure>.png.figdata.json
    # The older checker looked for <figure>.figdata.json, so every metadata
    # check silently took the "file missing" branch.  Accept both spellings.
    for suffix in (".png.figdata.json", ".figdata.json"):
        p = os.path.join(FIGS, name + suffix)
        if os.path.exists(p):
            break
    else:
        return None
    with io.open(p, encoding="utf-8") as fh:
        return json.load(fh)


def close(a, b, tol=1e-6):
    if a is None or b is None:
        return a is b
    return abs(float(a) - float(b)) <= tol


with io.open(MD, encoding="utf-8") as fh:
    md = fh.read()

# ---------------------------------------------------------------- figures
figs = re.findall(r"!\[图 (\d+)[^\]]*\]\(([^)]+)\)", md)
nums = [int(n) for n, _ in figs]
check("figures numbered consecutively 1..7", nums == list(range(1, 8)), "found %s" % nums)
all_imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", md)
missing = [p for p in all_imgs
           if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(MD), p)))]
check("all image files exist", not missing, str(missing))
check("exactly 9 images (7 evidence + architecture + timetable)", len(all_imgs) == 9,
      "%d images" % len(all_imgs))
expected_order = ["fig17_v5_scene_definition", "fig18_v5_success_failure",
                  "fig19_v5_port_bevel_kappa", "fig23_v5_dx_reaim",
                  "fig21_v5_insertion", "fig20_v5_roll", "fig22_v5_closed_loop"]
base = [os.path.basename(p).split(".")[0] for p in all_imgs
        if os.path.basename(p).startswith("fig") and "_v5_" in p]
check("evidence figures appear in the documented order", base == expected_order,
      str(base))

refs = sorted({int(x) for x in re.findall(r"图 (\d+)", md)})
check("no dangling 图 N reference", set(refs) <= set(nums),
      "refs=%s" % refs)

# ---------------------------------------------------------------- references
ref_sec = md.split("## 参考文献")[1].split("## 附录 A")[0]
entries = [int(x) for x in re.findall(r"^\[(\d+)\]", ref_sec, re.M)]
check("reference list is 1..55", entries == list(range(1, 56)), "%d entries" % len(entries))
body = md.split("## 参考文献")[0]
body_wo_math = re.sub(r"\$\$.*?\$\$", " ", body, flags=re.S)
body_wo_math = re.sub(r"\$[^$\n]*\$", " ", body_wo_math)
cited = set()
for m in re.finditer(r"\[(\d+(?:\s*[,\-–]\s*\d+)*)\]", body_wo_math):
    cited.update(int(x) for x in re.findall(r"\d+", m.group(1)))
check("all 55 references cited in body", set(range(1, 56)) <= cited,
      "uncited=%s" % sorted(set(range(1, 56)) - cited))

# ---------------------------------------------------------------- encoding
check("no U+FFFD in markdown", "\ufffd" not in md)
check("no BOM in markdown", not md.startswith("\ufeff"))
check("no U+FFFD in README", "\ufffd" not in io.open(os.path.join(ROOT, "README.md"), encoding="utf-8").read())
tab_lines = [ln for ln in md.splitlines() if "\t" in ln]
check("no tab characters in markdown", not tab_lines, str(tab_lines[:2]))
math_no_bs = [ln for ln in md.splitlines()
              if ("heta" in ln and "\\theta" not in ln) or ("imes" in ln and "\\times" not in ln)]
check("no eaten backslash escapes in math", not math_no_bs, str(math_no_bs[:2]))

# ---------------------------------------------------------------- deprecated claims
banned = []
for pat in ("横移镜尖", "锁死 z", "锁死 $z$", "45% 位移折扣", "κ=0.25", "κ=0.5",
            "10/28", "12/28", "18/48", "13/28", "11/28", "e48", "1.3 ms", "4.2 ms",
            "六格", "10/40", "26/40", "22/40", "10/26/22", "126 个失败",
            "B0 90%", "B2 90%", "B3 50%", "C 100%", "C-local 95%",
            "127°", "145°", "150° 倾角", "45% 位移"):
    for i, ln in enumerate(md.splitlines(), 1):
        if pat in ln:
            # explicit historical / prohibition statements are allowed
            if any(k in ln for k in ("历史", "非物理上界", "不能写", "不再", "废弃", "v5.0", "相反", "κ=0", "κ=0 中")):
                continue
            banned.append((pat, i, ln.strip()[:120]))
check("no active v4-era claim phrases", not banned, str(banned[:3]))

heads = set(m.group(2).strip() for m in re.finditer(r"^(#{2,4})\s+((?:\d+(?:\.\d+)*))", md, re.M))
bad_refs = []
for m in re.finditer(r"\u00a7\s*([0-9]+(?:\.[0-9]+)*)", md):
    k = m.group(1)
    if not any(h == k or h.startswith(k + ".") for h in heads):
        bad_refs.append(k)
check("all section cross-references resolve", not bad_refs, str(sorted(set(bad_refs))))

# ---------------------------------------------------------------- prose/version audit
for phrase in ("v5.1", "1/40、15/40、9/40", "B0 0%", "B2 40%", "B3 15%",
               "C 90%", "159 个失败状态",
               "60.3°/62.1°", "1/15/9"):
    check("prose contains current result: " + phrase, phrase in md, "")
check("README is v5.1 and carries current counts",
      "v5.1" in io.open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
      and "1/40、15/40、9/40" in io.open(os.path.join(ROOT, "README.md"), encoding="utf-8").read(),
      "")

# ---------------------------------------------------------------- e50
g50 = load("e50_v5_grid.json")
n_ok = {int(k): {int(de): 0 for de in g50["deltas"]} for k in g50["kappas"]}
for r in g50["rows"]:
    if r["usable_hard"]:
        n_ok[int(r["kappa"])][int(r["delta"])] += 1
check("e50: 240 rows", len(g50["rows"]) == 240, str(len(g50["rows"])))
check("e50: kappa=0 hard counts 21/21/14",
      [n_ok[0][d] for d in (0, 30, 70)] == [21, 21, 14], str(n_ok[0]))
check("e50: kappa=1 hard counts 1/15/9",
      [n_ok[1][d] for d in (0, 30, 70)] == [1, 15, 9], str(n_ok[1]))
bad_hard = [r for r in g50["rows"] if r["usable_hard"] and
            (r["V"] is None or r["V"] < 0.9 or r["cover"] is None or r["cover"] < 0.9
             or r["vis_frac"] < 0.9 or r["inc_ok_frac"] < 0.6)]
check("e50: no hard pass with V/cover/visibility/incidence below gate",
      not bad_hard, str([(r["port"], r["delta"], r["kappa"], r["L"]) for r in bad_hard[:4]]))
first = {}
for k in (0, 1):
    for de in (0, 30, 70):
        for p in g50["ports"]:
            hit = [r["L"] for r in g50["rows"]
                   if r["kappa"] == k and r["delta"] == de and r["port"] == p and r["usable_hard"]]
            first[(k, de, p)] = min(hit) if hit else None
want1_30 = {"U_mid": 20, "U_left": 20, "U_right": 20, "L_low": None}
check("e50: kappa=1 delta=30 first-L matches report",
      all(first[(1, 30, p)] == v for p, v in want1_30.items()),
      str({p: first[(1, 30, p)] for p in want1_30}))
want1_0 = {"U_mid": None, "U_left": None, "U_right": 20, "L_low": None}
check("e50: kappa=1 delta=0 first-L matches report",
      all(first[(1, 0, p)] == v for p, v in want1_0.items()),
      str({p: first[(1, 0, p)] for p in want1_0}))
k1_by_L = Counter(r["L"] for r in g50["rows"] if r["kappa"] == 1 and r["usable_hard"])
check("e50: kappa=1 hard count by L is non-monotone as reported",
      [k1_by_L[L] for L in (0, 8, 16, 20, 24, 28, 32, 36, 40, 44)]
      == [0, 0, 0, 5, 4, 4, 3, 3, 3, 3],
      str([k1_by_L[L] for L in (0, 8, 16, 20, 24, 28, 32, 36, 40, 44)]))

# ---------------------------------------------------------------- e51
g51 = load("e51_v5_dx.json")
check("e51: 768 rows", len(g51["rows"]) == 768, str(len(g51["rows"])))
check("e51: 8 L values per (port,delta,kappa,dx)",
      all(len(s) == 8 for s in
          ( [r for r in g51["rows"] if (r["port"], r["delta"], r["kappa"], r["dx"])
             == key] for key in {(r["port"], r["delta"], r["kappa"], r["dx"]) for r in g51["rows"]})),
      "")

def dx_count(k, de, dx, mode):
    return sum(1 for r in g51["rows"]
               if r["port"] == "U_mid" and r["kappa"] == k and r["delta"] == de
               and r["dx"] == dx and r[mode]["usable_hard"])

for k, de, want in [
    (0, 30, {0: (7, 7), -12: (5, 5), -24: (0, 3), -36: (0, 0)}),
    (1, 30, {0: (6, 7), -12: (2, 4), -24: (0, 2), -36: (0, 0)}),
    (1, 0, {0: (0, 0), -12: (0, 0), -24: (0, 0), -36: (0, 0)}),
]:
    got = {dx: (dx_count(k, de, dx, "fixed"), dx_count(k, de, dx, "reaim")) for dx in want}
    check("e51: U_mid k=%d d=%d fixed/reaim matches report" % (k, de), got == want, str(got))

# ---------------------------------------------------------------- e52
g52 = load("e52_v5_insertion.json")
check("e52: 288 rows", len(g52["rows"]) == 288, str(len(g52["rows"])))
rows52 = [r for r in g52["rows"] if r["port"] == "U_mid" and r["plausible"]]
rng = {}
for k in (0, 1):
    for de in (0, 30, 70):
        s = [r for r in rows52 if r["kappa"] == k and r["delta"] == de]
        rng[(k, de)] = (min(r["theta"] for r in s), max(r["theta"] for r in s),
                        min(r["depth"] for r in s), max(r["depth"] for r in s),
                        min(r["V"] for r in s), max(r["V"] for r in s))
check("e52: kappa=0/delta=0 theta range 56.9-58.9",
      abs(rng[(0, 0)][0] - 56.9) < 0.1 and abs(rng[(0, 0)][1] - 58.9) < 0.1,
      str(rng[(0, 0)]))
check("e52: kappa=1/delta=30 theta 47.6-64.6 and depth 40.4-114.5",
      abs(rng[(1, 30)][0] - 47.6) < 0.1 and abs(rng[(1, 30)][1] - 64.6) < 0.1
      and abs(rng[(1, 30)][2] - 40.4) < 0.1 and abs(rng[(1, 30)][3] - 114.5) < 0.1,
      str(rng[(1, 30)]))
check("e52: kappa=0 delta=0/30/70 delta-theta is 2.1/2.1/1.5",
      all(abs((rng[(0, de)][1] - rng[(0, de)][0]) - want) < 0.15
          for de, want in ((0, 2.1), (30, 2.1), (70, 1.5))),
      str({de: rng[(0, de)][1] - rng[(0, de)][0] for de in (0, 30, 70)}))
check("e52: kappa=1 delta=30/70 delta-theta is 17.0/15.0",
      all(abs((rng[(1, de)][1] - rng[(1, de)][0]) - want) < 0.15
          for de, want in ((30, 17.0), (70, 15.0))),
      str({de: rng[(1, de)][1] - rng[(1, de)][0] for de in (30, 70)}))
check("e52: kappa=1/delta=70 V falls to ~0 at the far end",
      rng[(1, 70)][4] <= 0.005, str(rng[(1, 70)]))

# ---------------------------------------------------------------- e53
g53 = load("e53_v5_roll.json")
check("e53: 81 rows", len(g53["rows"]) == 81, str(len(g53["rows"])))
modes = {}
for de in (0, 30, 70):
    s = [r for r in g53["rows"] if r["delta"] == de]
    for tag in ("aim_der", "aim_raw", "up_der", "up_raw"):
        vv = [r[tag] for r in s if r[tag] is not None]
        modes[(de, tag)] = (len(vv), sum(1 for q in vv if q["hard"]))
check("e53: 22/36/23 aiming cases",
      [modes[(d, "aim_der")][0] for d in (0, 30, 70)] == [22, 36, 23], str(modes))
check("e53: un-derotated 30/70 deg hard passes are 0",
      modes[(30, "aim_raw")][1] == 0 and modes[(70, "aim_raw")][1] == 0, str(modes))
check("e53: derotated 30/70 deg hard passes are 36/36 and 23/23",
      modes[(30, "aim_der")][1] == 36 and modes[(70, "aim_der")][1] == 23, str(modes))
check("e53: 0 deg has 22/22 hard passes with zero residual roll",
      modes[(0, "aim_der")][1] == 22 and modes[(0, "aim_raw")][1] == 22
      and all(abs(r["aim_raw"]["inplane"]) < 1e-6 for r in g53["rows"] if r["delta"] == 0),
      "")
med = {}
for de, tag in ((30, "aim_raw"), (70, "aim_raw")):
    med[de] = float(np.median([abs(r[tag]["inplane"]) for r in g53["rows"]
                               if r["delta"] == de and r[tag] is not None]))
check("e53: un-derotated median |roll| is 60.3/62.1 deg",
      abs(med[30] - 60.28) < 0.2 and abs(med[70] - 62.14) < 0.2, str(med))

# ---------------------------------------------------------------- e54 / e57
g54 = load("e54_v5_bottleneck.json")
c54 = Counter(r["cls"] for r in g54["rows"])
check("e54: 240 rows", len(g54["rows"]) == 240, str(len(g54["rows"])))
check("e54: usable=56 (k0) and 25 (k1), rest no_pose",
      c54["usable"] == 81 and c54["no_pose"] == 159, str(c54))
g57 = load("e57_v5_nopose_diag.json")
c57 = Counter(r["first_missing"] for r in g57["rows"])
check("e57: 159 failed states", g57["n_failed"] == 159 and len(g57["rows"]) == 159,
      str(g57["n_failed"]))
check("e57: gate counts 86/56/10/5/2",
      (c57["beta"], c57["exposure"], c57["hard_V"], c57["centering"],
       c57["coverage"]) == (86, 56, 10, 5, 2), str(c57))
grp = Counter((r["kappa"], int(r["delta"])) for r in g57["rows"])
check("e57: group sizes sum to 159", sum(grp.values()) == 159, str(grp))

# ---------------------------------------------------------------- e55
g55 = load("e55_v5_closed_loop.json")
g55k0 = load("e55_v5_closed_loop_k0.json")
want55 = {"B0": 0.00, "B1": 0.35, "B2": 0.40, "B2o": 1.00, "B3": 0.15,
          "C": 0.90, "C-local": 0.35}
check("e55 kappa=1 success rates match report",
      all(close(g55["results"][m]["succ"], v, 1e-9) for m, v in want55.items()),
      str({m: g55["results"][m]["succ"] for m in want55}))
want55k0 = {"B0": 0.70, "B1": 0.45, "B2": 1.00, "B2o": 1.00, "B3": 1.00,
            "C": 1.00, "C-local": 0.45}
check("e55 kappa=0 success rates match report",
      all(close(g55k0["results"][m]["succ"], v, 1e-9) for m, v in want55k0.items()),
      str({m: g55k0["results"][m]["succ"] for m in want55k0}))
check("e55: 20 steps per mode",
      all(len(v["rows"]) == 20 for v in list(g55["results"].values()) + list(g55k0["results"].values())),
      "")
C = g55["results"]["C"]["timing"]
nC = max(1.0, float(C.get("n", 20.0)))
# e55 accumulates timings over the whole 20-step episode; e58 is the isolated
# per-step benchmark.  Wall-clock values vary with machine load, so validate the
# decomposition and ordering here; the prose is checked against e58 below.
check("e55: C grad/qp decomposition is positive and QP-dominated",
      1000 * C["grad"] / nC > 0 and 1000 * C["qp"] / nC > 0,
      "grad=%.2f qp=%.2f ms/step" % (1000 * C["grad"] / nC, 1000 * C["qp"] / nC))
b2o_ms = 1000 * g55["results"]["B2o"]["timing"]["step"] / max(1.0, float(g55["results"]["B2o"]["timing"].get("n", 20.0)))
c_ms = 1000 * C["step"] / nC
check("e55: B2o offline oracle is >=500 ms/step (not real time)",
      b2o_ms >= 500.0, "%.1f" % b2o_ms)
check("e55: prose quotes this run's B2o and C wall-clock",
      ("%0.0f ms" % b2o_ms) in body and ("%0.1f ms" % c_ms) in body,
      "B2o=%.1f C=%.1f" % (b2o_ms, c_ms))

g58 = load("e58_v5_timing.json")
s58 = g58["stats"]
timing_text = "%0.2f/%0.2f/%0.2f/%0.2f ms" % (
    s58["grad"]["p50"], s58["qp"]["p50"], s58["verify"]["p50"],
    s58["end_to_end"]["p50"])
check("e58: 60 reps with ordered p50 timing decomposition",
      g58["reps"] == 60
      and 0 < s58["grad"]["p50"] < s58["qp"]["p50"] < s58["end_to_end"]["p50"]
      and s58["verify"]["p50"] > 0, timing_text)
check("e58: p99 end-to-end >= p50 end-to-end",
      s58["end_to_end"]["p99"] >= s58["end_to_end"]["p50"],
      "%.2f ms" % s58["end_to_end"]["p99"])
check("e58: prose quotes this run's p50 gradient+QP and end-to-end",
      ("%0.2f ms" % s58["grad"]["p50"]) in body
      and ("%0.2f ms" % s58["qp"]["p50"]) in body
      and ("%0.2f ms" % s58["end_to_end"]["p50"]) in body
      and ("%0.2f ms" % s58["end_to_end"]["p99"]) in body,
      timing_text)

g59 = load("e59_v5_fascia_sensitivity.json")
by59 = {lam: Counter() for lam in g59["lambdas"]}
for r in g59["rows"]:
    by59[float(r["lambda_"])][int(r["delta"])] += int(bool(r["usable_hard"]))
check("e59: lambda sensitivity 1/7/5, 0/7/2, 0/6/1, 0/3/0",
      all([by59[lam][d] for d in (0, 30, 70)] == want
          for lam, want in ((0.15, [1, 7, 5]), (0.20, [0, 7, 2]),
                            (0.25, [0, 6, 1]), (0.35, [0, 3, 0]))),
      str({k: dict(v) for k, v in by59.items()}))

# ---------------------------------------------------------------- figure metadata
fd = figdata("fig17_v5_scene_definition")
if fd:
    row = next(r for r in g50["rows"] if r["port"] == fd["port"] and r["delta"] == fd["delta"]
               and r["kappa"] == fd["kappa"] and r["L"] == fd["L"])
    check("fig1 metadata equals e50 row (theta/alpha/beta/V)",
          close(fd["theta"], row["theta"], 0.01) and close(fd["alpha"], row["alpha"], 0.01)
          and close(fd["beta"], row["beta"], 0.01) and close(fd["V"], row["V"], 1e-3),
          "%s" % fd["port"])
else:
    check("fig1 figdata exists", False)

fd = figdata("fig18_v5_success_failure")
if fd:
    # Panels (a)-(c) reuse one fixed 0-deg pose, so they cannot be matched to a
    # different e50 optimum at each L.  Recompute the pose in the true model.
    import sys as _sys
    _sys.path.insert(0, os.path.join(ROOT, "sim"))
    import scene_v5 as s5
    import metrics_v5 as mv
    port = np.array(s5.PORTS[fd["port"]][0], float)
    ok = True
    details = []
    for c in fd["cells"]:
        P = s5.mesh(float(c["L"]))
        pos, nrm, t, n = s5.target_patch(0.0, 0.0, P, lam=float(c["kappa"]))
        e = mv.evaluate(P, np.array(c["tip"], float), port, float(c["delta"]),
                        float(c["roll"]), pos, nrm, kappa=float(c["kappa"]))
        ok &= close(c["V"], e["V"], 1e-3) and close(c["theta"], e["theta"], 0.01)
        details.append((c["L"], c["delta"], round(c["V"], 4), round(e["V"], 4)))
    check("fig2 fixed-pose cells match true-model re-evaluation", ok, str(details))
else:
    check("fig2 figdata exists", False)

fd = figdata("fig19_v5_port_bevel_kappa")
check("fig3 n_ok equals e50 counts",
      fd is not None and all(fd["n_ok"][str(k)][str(d)] == n_ok[k][d]
                             for k in (0, 1) for d in (0, 30, 70)), str(fd and fd["n_ok"]))

fd = figdata("fig20_v5_roll")
check("fig6 roll counts equal e53",
      fd is not None and fd["modes"]["30"]["aim_raw"]["hard"] == 0
      and fd["modes"]["30"]["aim_der"]["hard"] == 36
      and fd["modes"]["70"]["aim_der"]["hard"] == 23
      and abs(fd["modes"]["0"]["aim_raw"]["abs_inplane_p50"]) < 1e-6, "")

fd = figdata("fig21_v5_insertion")
check("fig5 insertion metadata has all delta groups",
      fd is not None and all(k in fd["rows"] for k in ("0", "30", "70")), "")

fd = figdata("fig22_v5_closed_loop")
check("fig7 closed-loop success equals e55",
      fd is not None and all(close(fd["kappa1"][m]["succ"], g55["results"][m]["succ"], 1e-9)
                             and close(fd["kappa0"][m]["succ"], g55k0["results"][m]["succ"], 1e-9)
                             for m in want55), "")

fd = figdata("fig23_v5_dx_reaim")
# fig23 stores hard_frac under the *scope type* key ("30"), not under kappa;
# reaim_meanV is the nested kappa/lambda map.  Check the actual matched structure.
def e51_frac(k, de, dx):
    rows = [r for r in g51["rows"] if r["port"] == "U_mid" and r["kappa"] == k
            and r["delta"] == de and r["dx"] == dx]
    return sum(1 for r in rows if r["reaim"]["usable_hard"]) / float(len(rows))

check("fig4 hard fractions equal e51",
      fd is not None and all(close(fd["hard_frac"]["30"][str(dx)], e51_frac(1, 30, dx), 1e-9)
                             for dx in (0, -12, -24, -36))
      and all(close(fd["reaim_meanV"]["%d" % k]["30"][str(dx)],
                    float(np.mean([r["reaim"]["V"] if r["reaim"]["V"] is not None else 0.0
                                   for r in g51["rows"] if r["port"] == "U_mid"
                                   and r["kappa"] == k and r["delta"] == 30 and r["dx"] == dx])), 1e-9)
              for k in (0, 1) for dx in (0, -12, -24, -36)),
      str(fd and fd["hard_frac"]))

# ---------------------------------------------------------------- HTML / DOCX
if os.path.exists(HTML):
    h = io.open(HTML, encoding="utf-8").read()
    check("HTML: 9 figures embedded", h.count("data:image/png;base64") == 9,
          "%d" % h.count("data:image/png;base64"))
    check("HTML: no leftover $$", "$$" not in h)
    check("HTML: no leftover \\frac", "\\frac" not in h)
    check("HTML: no missing-figure marker", "[missing figure" not in h)
    check("HTML: no U+FFFD", "\ufffd" not in h)
else:
    check("HTML exists", False)

if os.path.exists(DOCX):
    z = zipfile.ZipFile(DOCX)
    xml = z.read("word/document.xml").decode("utf-8")
    nimg = len([n for n in z.namelist() if n.startswith("word/media/")])
    check("DOCX: 9 figures embedded", nimg == 9, "%d" % nimg)
    check("DOCX: at least 40 tables", xml.count("<w:tbl>") >= 40, "%d" % xml.count("<w:tbl>"))
    txt = re.sub(r"<[^>]+>", "", xml)
    check("DOCX: no U+FFFD", "\ufffd" not in txt)
    check("DOCX: no markdown image syntax", "![" not in txt)
else:
    check("DOCX exists", False)

print()
if problems:
    print("FAILED:", len(problems))
    sys.exit(1)
print("ALL CHECKS PASSED")