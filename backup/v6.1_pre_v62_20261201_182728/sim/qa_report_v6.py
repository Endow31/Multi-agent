# -*- coding: utf-8 -*-
"""v6 report consistency check (JSON <-> prose <-> figures <-> HTML/DOCX).

Run from the repository root:  python -X utf8 sim/qa_report_v6.py
"""
import base64, hashlib, io, json, os, re, zipfile
from collections import Counter
from PIL import Image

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
    for suffix in (".png.figdata.json", ".figdata.json"):
        p = os.path.join(FIGS, name + suffix)
        if os.path.exists(p):
            with io.open(p, encoding="utf-8") as fh:
                return json.load(fh)
    return None


def num(s):
    s = s.replace("**", "").replace(",", "").replace("%", "").strip()
    return float(s)


def table_rows(md, header):
    """Return the markdown table starting at the line containing `header`."""
    lines = md.splitlines()
    for i, ln in enumerate(lines):
        if header in ln and ln.strip().startswith("|"):
            rows = []
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            return rows
    return None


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
check("exactly 8 images (7 evidence + architecture)", len(all_imgs) == 8,
      "%d images" % len(all_imgs))
expected_order = ["fig24_v6_scene_definition", "fig25_v6_retraction_coupling",
                  "fig26_v6_grid_port_scope_kappa", "fig27_v6_success_failure",
                  "fig28_v6_insertion", "fig29_v6_roll", "fig30_v6_closed_loop"]
base = [os.path.basename(p).split(".")[0] for p in all_imgs
        if os.path.basename(p).startswith("fig") and "_v6_" in p]
check("evidence figures appear in the documented order", base == expected_order, str(base))
refs = sorted({int(x) for x in re.findall(r"图 (\d+)", md)})
check("no dangling 图 N reference", set(refs) <= set(nums), "refs=%s" % refs)
for name in expected_order:
    check("figure exists: " + name, os.path.exists(os.path.join(FIGS, name + ".png")))
    check("figure sidecar exists: " + name,
          figdata(name) is not None)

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
readme = io.open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
check("no U+FFFD in README", "\ufffd" not in readme)
check("no tab characters in markdown", not any("\t" in ln for ln in md.splitlines()))
math_no_bs = [ln for ln in md.splitlines()
              if ("heta" in ln and "\\theta" not in ln) or ("imes" in ln and "\\times" not in ln)]
check("no eaten backslash escapes in math", not math_no_bs, str(math_no_bs[:2]))

fresh_banned = ["5 维", "5维", "L∈[18,44]", "24-L", "横移镜尖", "C 75%", "B3=0%",
                "814.0 ms/步", "1014.3 ms/步", "28.77 s", "33.39 s",
                "C=C-local=75%", "0.19,0.00"]
for token in fresh_banned:
    check("no stale v6.0 wording: %s" % token, token not in md)
check("report states v6.1 version", "v6.1" in md)
check("report states kappa1 C-local 65 > C 55",
      "C-local=65%" in md and "C=55%" in md)

# ---------------------------------------------------------------- deprecated claims
banned = ["v5.1", "v5.0", "e50", "e51", "e52", "e53", "e54", "e55", "e56", "e57", "e58",
          "e59", "21/40", "15/40", "9/40", "36/36", "23/23", "45%", "锁死 z", "锁死 $z$",
          "横移镜尖", "补角", "20.03", "25.79", "28.66", "L=", "L^*", "/25", "每格 25",
          "每格 40", "10/40", "26/40", "22/40", "126 个失败", "127°", "145°"]
hits = []
for pat in banned:
    for i, ln in enumerate(md.splitlines(), 1):
        if pat in ln:
            hits.append((pat, i, ln[:160]))
check("no deprecated version/terminology/number", not hits, str(hits[:4]))

# ---------------------------------------------------------------- e60 grid
g60 = load("e60_v6_grid.json")
check("e60: 1920 states", len(g60["rows"]) == 1920, str(len(g60["rows"])))
check("e60: psi 16 x rho 5 x kappa 2 x delta 3 x port 4",
      len(g60["psi"]) * len(g60["rho"]) * len(g60["kappas"]) * len(g60["deltas"]) * len(g60["ports"]) == 1920)
g67 = load("e67_v6_summary.json")
check("e67: version v6.1", g67.get("version") == "v6.1", str(g67.get("version")))
check("e67: nonconvex rescue is present and true",
      g67.get("nonconvex", {}).get("rescued") is True, str(g67.get("nonconvex", {}).get("rescued")))
check("e67: timing summary has p50/p99",
      g67.get("timing_summary", {}).get("p50_ms", 0) > 0
      and g67.get("timing_summary", {}).get("p99_ms", 0) > 0)
for k in ("0", "1"):
    for p in ("U_mid", "U_left", "U_right", "L_low"):
        for d in ("0", "30", "70"):
            check("e67 grid_total k%s %s %s = 80" % (k, p, d),
                  g67["grid_total"][k][p][d] == 80, str(g67["grid_total"][k][p][d]))
counts = Counter((str(int(r["kappa"])), r["port"], str(int(r["delta"])))
                 for r in g60["rows"] if r["usable_hard"])
for k in ("0", "1"):
    for p in ("U_mid", "U_left", "U_right", "L_low"):
        for d in ("0", "30", "70"):
            check("e67 counts == e60 aggregation k%s %s %s" % (k, p, d),
                  g67["grid_counts"][k][p][d] == counts[(k, p, d)],
                  "%s vs %s" % (g67["grid_counts"][k][p][d], counts[(k, p, d)]))
rows = table_rows(md, "| κ | 端口 | 0° | 30° | 70° | 每格状态数 |")
check("report grid table found", rows is not None)
if rows:
    table = {}
    for r in rows[2:]:
        if len(r) >= 6 and r[0] in ("0", "1"):
            table[(r[0], r[1])] = (int(r[2]), int(r[3]), int(r[4]), int(r[5]))
    ok = True
    for k in ("0", "1"):
        for p in ("U_mid", "U_left", "U_right", "L_low"):
            want = tuple(g67["grid_counts"][k][p][d] for d in ("0", "30", "70")) + (80,)
            if table.get((k, p)) != want:
                ok = False
                print("     grid mismatch", k, p, table.get((k, p)), want)
    check("report grid table matches e67/e60", ok)
    check("report uses /80 cells", all(r[5] == "80" for r in rows[2:] if len(r) >= 6 and r[0] in ("0", "1")))

# ---------------------------------------------------------------- e61 pure retraction
g61 = load("e61_v6_pure_retraction.json")
check("e61: 310 rows", len(g61["rows"]) == 310, str(len(g61["rows"])))
pure = {}
for k in ("0", "1"):
    for rho in ("12", "16", "20", "24", "30"):
        s = [r for r in g61["rows"] if str(int(r["kappa"])) == k and str(int(r["rho"])) == rho]
        exposed = [r["psi"] for r in s if r["exposed"] >= 1.0]
        pure[(k, rho)] = (
            min(exposed) if exposed else None,
            max(r["exposed"] for r in s),
            sum(1 for r in s if r["active"] and r["active"]["usable_hard"]),
            sum(1 for r in s if r["fixed"] and r["fixed"]["usable_hard"]),
        )
rows = table_rows(md, "| κ | ρ | 首次完全暴露 ψ | 最大暴露 | 主动硬达标 | 固定硬达标 |")
check("report pure-retraction table found", rows is not None)
if rows:
    ok = True
    seen = 0
    for r in rows[2:]:
        if len(r) < 6 or not r[0].isdigit():
            continue
        seen += 1
        k, rho = r[0], r[1]
        fe, mx, act, fix = pure[(k, rho)]
        fe_s = "无" if fe is None else ("%g°" % fe)
        if r[2] != fe_s or abs(num(r[3]) - mx) > 5e-4 or r[4].replace("**", "") != "%d/31" % act or r[5].replace("**", "") != "%d/31" % fix:
            ok = False
            print("     pure mismatch", k, rho, r[2:6], (fe_s, "%.3f" % mx, "%d/31" % act, "%d/31" % fix))
    check("report pure-retraction table matches e61", ok and seen == 10, "rows=%d" % seen)

row = [r for r in g61["rows"] if r["kappa"] == 1 and r["rho"] == 16 and r["psi"] == 150][0]
check("e61 kappa=1 rho=16 psi=150 shift 7.78 mm",
      abs(row["target_shift"] - 7.784548742489867) < 1e-9, "%.3f" % row["target_shift"])
check("e61 kappa=1 rho=16 psi=150 tilt 11.94 deg",
      abs(row["normal_tilt"] - 11.939773344160391) < 1e-9, "%.2f" % row["normal_tilt"])
check("e61 kappa=1 rho=16 psi=150 z 5.03 mm",
      abs(row["target"][2] - 5.02546551175478) < 1e-9, "%.3f" % row["target"][2])
check("e61 kappa=1 rho=16 psi=150 normal up (nz=0.978)",
      abs(row["normal"][2] - 0.9783656073938527) < 1e-9, "%.4f" % row["normal"][2])

# ---------------------------------------------------------------- e62 active switch
g62 = load("e62_v6_active_switch.json")
sw = {}
for dx in (-36, -24, -12, 0):
    s = [r for r in g62["rows"] if abs(r["dx"] - dx) < 1e-9]
    sw[dx] = (sum(1 for r in s if r["exposed"] >= 1.0), sum(1 for r in s if r["usable_hard"]))
check("e62 exposed/hard dx=0 -> 5/5", sw[0] == (5, 5), str(sw[0]))
check("e62 exposed/hard dx=-12 -> 3/0", sw[-12] == (3, 0), str(sw[-12]))
check("e62 exposed/hard dx=-24/-36 -> 0/0", sw[-24] == (0, 0) and sw[-36] == (0, 0), str(sw))
rows = table_rows(md, "| dx (mm) | 完全暴露数 / 9 | 硬达标数 / 9 | 平均 V |")
check("report active-switch table found", rows is not None)
if rows:
    ok = True
    for r in rows[2:]:
        if len(r) < 4 or not r[0].replace("-", "").isdigit():
            continue
        dx = int(r[0])
        if (r[1].replace("**", ""), r[2].replace("**", "")) != ("%d" % sw[dx][0], "%d" % sw[dx][1]):
            ok = False
            print("     switch mismatch", dx, r[1:3], sw[dx])
    check("report active-switch table matches e62", ok)

# ---------------------------------------------------------------- e63 insertion / roll
g63 = load("e63_v6_insertion_roll.json")
check("e63: 126 insertion rows", len(g63["insertion"]) == 126, str(len(g63["insertion"])))
check("e63: 15 roll cases", len(g63["roll"]) == 15, str(len(g63["roll"])))
ins = {}
for de in (0, 30, 70):
    for ds in (-20, 0, 20, 40):
        s = [r for r in g63["insertion"] if int(r["delta"]) == de and int(r["ds"]) == ds and r["plausible"]]
        ins[(de, ds)] = s
def med(xs):
    xs = sorted(xs)
    n = len(xs)
    return 0.5 * (xs[(n - 1) // 2] + xs[n // 2]) if n else None
check("e63 30deg ds=0: 5 plausible, V median 0.960",
      len(ins[(30, 0)]) == 5 and abs(med([r["V"] for r in ins[(30, 0)]]) - 0.96) < 5e-3,
      str(med([r["V"] for r in ins[(30, 0)]])))
check("e63 30deg ds=+20: 5 plausible, V median 0.407",
      len(ins[(30, 20)]) == 5 and abs(med([r["V"] for r in ins[(30, 20)]]) - 0.407) < 5e-3,
      str(med([r["V"] for r in ins[(30, 20)]])))
rows = table_rows(md, "| δ | Δs (mm) | V 中位 | V 范围 | θ 范围 | 视距范围 (mm) |")
check("report insertion table found", rows is not None)
if rows:
    want = [("0°", "0", 0.196), ("0°", "+20", 0.000), ("30°", "−20", 0.185),
            ("30°", "0", 0.960), ("30°", "+20", 0.407), ("30°", "+40", 0.000),
            ("70°", "−20", 0.029), ("70°", "0", 0.475)]
    got = [(r[0], r[1], num(r[2])) for r in rows[2:] if len(r) >= 6]
    check("report insertion table matches e63 medians",
          len(got) == len(want) and all(a[0] == b[0] and a[1] == b[1] and abs(a[2] - b[2]) < 5e-3
                                        for a, b in zip(got, want)), str(got))

roll = {}
for de in ("0", "30", "70"):
    s = [r for r in g63["roll"] if str(int(r["delta"])) == de]
    roll[de] = {
        "aim_der": (sum(1 for r in s if r["aim_der"]["hard"]),
                    sum(abs(r["aim_der"]["inplane"]) for r in s) / len(s)),
        "aim_raw": (sum(1 for r in s if r["aim_raw"]["hard"]),
                    sum(abs(r["aim_raw"]["inplane"]) for r in s) / len(s)),
    }
check("e63 30deg aim_raw 0/5 hard, residual ~40.2 deg",
      roll["30"]["aim_raw"][0] == 0 and abs(roll["30"]["aim_raw"][1] - 40.2143) < 0.1,
      str(roll["30"]["aim_raw"]))
check("e63 30deg aim_der 5/5 hard, residual 0",
      roll["30"]["aim_der"][0] == 5 and roll["30"]["aim_der"][1] < 1e-9,
      str(roll["30"]["aim_der"]))
check("e63 70deg aim_raw 0/5 hard, residual ~52.4 deg",
      roll["70"]["aim_raw"][0] == 0 and abs(roll["70"]["aim_raw"][1] - 52.3637) < 0.1,
      str(roll["70"]["aim_raw"]))
check("e63 70deg aim_der 0/5 hard", roll["70"]["aim_der"][0] == 0, str(roll["70"]["aim_der"]))
check("e63 0deg all 0/5 hard", roll["0"]["aim_der"][0] == 0 and roll["0"]["aim_raw"][0] == 0)
fd = figdata("fig29_v6_roll")
if fd:
    check("fig29 roll sidecar matches e63",
          abs(fd["roll"]["30"]["aim_raw"]["abs_roll"] - roll["30"]["aim_raw"][1]) < 1e-6
          and fd["roll"]["30"]["aim_der"]["hard"] == 5
          and fd["roll"]["70"]["aim_der"]["hard"] == 0)


def _run_v61_mid(check, table_rows, figdata, md, num):
        g64 = load("e64_v6_closed_loop.json")
        check("e64: 20 steps", g64["nsteps"] == 20, str(g64["nsteps"]))
        check("e64: version v6.1", g64.get("version") == "v6.1", str(g64.get("version")))
        proto = g64.get("protocol", {})
        init = proto.get("shared_initial_state", {})
        check("e64: fair shared initial psi=20 rho=16",
              abs(init.get("psi", -1) - 20.0) < 1e-9 and abs(init.get("rho", -1) - 16.0) < 1e-9,
              str(init))
        check("e64: psi is exogenous pull script",
              proto.get("psi_is_exogenous_script") is True)
        check("e64: unified success gate",
              proto.get("success_gate") == "geom_exposed>=0.90 AND usable_hard",
              str(proto.get("success_gate")))
        check("e64: B2o is scope-only oracle",
              "scope-only" in str(proto.get("b2o", "")).lower(), str(proto.get("b2o")))
        check("e64: timing components declared disjoint",
              proto.get("timing_disjoint") == ["grad", "qp", "verify", "prep", "online_total"],
              str(proto.get("timing_disjoint")))

        want = {
            ("kappa1", "B0"): (0.10, 0.62829), ("kappa1", "B1"): (0.0, 0.0),
            ("kappa1", "B2"): (0.0, 0.11750), ("kappa1", "B2o"): (0.60, 0.57075),
            ("kappa1", "B3"): (0.50, 0.48965), ("kappa1", "C"): (0.55, 0.66890),
            ("kappa1", "C-local"): (0.65, 0.68848),
            ("kappa0", "B0"): (0.65, 0.69673), ("kappa0", "B1"): (0.0, 0.0),
            ("kappa0", "B2"): (0.0, 0.06750), ("kappa0", "B2o"): (0.65, 0.64557),
            ("kappa0", "B3"): (0.50, 0.51217), ("kappa0", "C"): (0.65, 0.72568),
            ("kappa0", "C-local"): (0.65, 0.70503),
        }
        for (k, m), (succ, meanV) in want.items():
            v = g64["results"][k][m]
            check("e64 %s %s succ=%.2f meanV=%.3f" % (k, m, succ, meanV),
                  abs(v["succ"] - succ) < 5e-4 and abs(v["meanV"] - meanV) < 5e-4,
                  "%.3f/%.3f" % (v["succ"], v["meanV"]))

        check("e64 kappa1: C-local > C (fair protocol reversal)",
              g64["results"]["kappa1"]["C-local"]["succ"] > g64["results"]["kappa1"]["C"]["succ"],
              "%.2f vs %.2f" % (g64["results"]["kappa1"]["C-local"]["succ"],
                                g64["results"]["kappa1"]["C"]["succ"]))
        check("e64 kappa0: C == B0 == C-local (no joint advantage)",
              abs(g64["results"]["kappa0"]["C"]["succ"] - g64["results"]["kappa0"]["B0"]["succ"]) < 1e-9
              and abs(g64["results"]["kappa0"]["C"]["succ"] - g64["results"]["kappa0"]["C-local"]["succ"]) < 1e-9,
              "%.2f" % g64["results"]["kappa0"]["C"]["succ"])

        for k in ("kappa0", "kappa1"):
            for m in ("C", "C-local"):
                u = g64["results"][k][m]["online_timing"]
                tr = g64["results"][k][m]["timing"]
                s = tr["grad"] + tr["qp"] + tr["verify"] + tr.get("prep", 0.0)
                check("e64 %s %s online components sum to total" % (k, m),
                      abs(s - u["step"]) < 2e-4, "%.4f vs %.4f" % (s, u["step"]))

        def ms_from_cell(s):
            s = s.replace("**", "").replace("ms/步", "").replace("ms", "").strip()
            return float(s)

        def sec_from_cell(s):
            s = s.replace("**", "").replace("s（一次）", "").replace("s", "").strip()
            return float(s)

        tbl_c = table_rows(md, "| κ | 梯度估计 | QP 求解 | 安全校验 | 预处理/其他 | 在线总耗时 | 慢层规划 |")
        check("report timing table found", tbl_c is not None)
        if tbl_c:
            ok = True
            seen = 0
            for r in tbl_c[2:]:
                if len(r) < 7 or r[0] not in ("0", "1"):
                    continue
                seen += 1
                c = g64["results"]["kappa" + r[0]]["C"]
                got = [round(ms_from_cell(r[i]), 2) for i in (1, 2, 3, 4)]
                first = [round(1000 * c["timing"][q], 2) for q in ("grad", "qp", "verify")]
                want4 = first + [round(1000 * c["online_timing"]["step"] - sum(first), 2)]
                got_o = round(ms_from_cell(r[5]), 2)
                want_o = round(1000 * c["online_timing"]["step"], 2)
                got_p = round(sec_from_cell(r[6]), 2)
                want_p = round(c["plan_sec_once"], 2)
                if abs(got[-1] - want4[-1]) > 0.011 or got[:3] != want4[:3] or got_o != want_o or got_p != want_p:
                    ok = False
                    print("     timing mismatch", r[0], got, want4, got_o, want_o, got_p, want_p)
                check("timing kappa%s components are disjoint and sum to total" % r[0],
                      abs(sum(got) - got_o) < 0.02)
                check("timing kappa%s slow plan matches e64" % r[0], got_p == want_p,
                      "%.2f vs %.2f" % (got_p, want_p))
            check("report timing table has both kappa rows", seen == 2, "rows=%d" % seen)

        rows = table_rows(md, "| κ | 策略 | 硬达标率 | 平均 V | 在线耗时 | 慢层一次规划 |")
        check("report closed-loop table found", rows is not None)
        if rows:
            parse = {}
            for r in rows[2:]:
                if len(r) >= 6 and r[0] in ("0", "1"):
                    parse[(r[0], r[1].split()[0])] = r
            ok = True
            for (k, m), (succ, meanV) in want.items():
                r = parse.get((k[-1], m))
                if r is None:
                    ok = False
                    print("     closed row missing", k, m)
                    continue
                if abs(num(r[2]) / 100.0 - succ) > 5e-4 or abs(num(r[3]) - meanV) > 1e-3:
                    ok = False
                    print("     closed mismatch", k, m, r[2:4], (succ, meanV))
                c = g64["results"][k][m]
                if round(ms_from_cell(r[4]), 1) != round(1000 * c["online_timing"]["step"], 1):
                    ok = False
                    print("     closed online mismatch", k, m, r[4])
                if c.get("plan_sec_once", 0.0) > 0:
                    if round(sec_from_cell(r[5]), 1) != round(c["plan_sec_once"], 1):
                        ok = False
                        print("     closed plan mismatch", k, m, r[5])
            check("report closed-loop table matches e64", ok)

        fd = figdata("fig30_v6_closed_loop")
        if fd:
            ok = True
            for k in ("kappa0", "kappa1"):
                for m in ("B0", "B1", "B2", "B2o", "B3", "C", "C-local"):
                    a = fd["closed"][k][m]
                    b = g64["results"][k][m]
                    if abs(a["succ"] - b["succ"]) > 1e-9 or abs(a["meanV"] - b["meanV"]) > 1e-9:
                        ok = False
                        print("     fig30 mismatch", k, m)
            check("fig30 closed-loop sidecar matches e64", ok)
            check("fig30 nonconvex sidecar matches e68",
                  "nonconvex" in fd and abs(fd["nonconvex"]["C-slow"]["final_V"] - 0.9676) < 5e-3)

        g65 = load("e65_v6_timing.json")
        check("e65: version v6.1", g65.get("version") == "v6.1", str(g65.get("version")))
        check("e65: 40 reps x 6 states", g65["reps"] == 40 and len(g65["states"]) == 6)
        check("e65 p50 sanity 5-20 ms / p99 5-25 ms",
              5.0 < g65["p50_end_to_end_ms"] < 20.0 and 5.0 < g65["p99_end_to_end_ms"] < 25.0,
              "%.3f/%.3f" % (g65["p50_end_to_end_ms"], g65["p99_end_to_end_ms"]))
        for s in g65["states"]:
            got = s["grad_ms"] + s["qp_ms"] + s["verify_ms"] + s["prep_ms"] + s["other_ms"]
            check("e65 state k%.0f components sum to end-to-end" % s["kappa"],
                  abs(got - s["end_to_end_ms"]) < 0.05,
                  "%.3f vs %.3f" % (got, s["end_to_end_ms"]))

        g68 = load("e68_v6_nonconvex.json")
        check("e68: version v6.1", g68.get("version") == "v6.1", str(g68.get("version")))
        check("e68: kappa=1 challenge state",
              g68["kappa"] == 1.0 and abs(g68["psi"] - 70.0) < 1e-9)
        check("e68: C-local fails at V approximately 0.771",
              not g68["arms"]["C-local"]["success"]
              and abs(g68["arms"]["C-local"]["final_V"] - 0.7706) < 5e-3,
              "%.4f" % g68["arms"]["C-local"]["final_V"])
        check("e68: C-slow rescues to V approximately 0.968",
              g68["arms"]["C-slow"]["success"]
              and abs(g68["arms"]["C-slow"]["final_V"] - 0.9676) < 5e-3,
              "%.4f" % g68["arms"]["C-slow"]["final_V"])
        check("e68: B2o scope-only oracle still fails",
              not g68["arms"]["B2o"]["success"]
              and abs(g68["arms"]["B2o"]["final_V"] - 0.8685) < 5e-3,
              "%.4f" % g68["arms"]["B2o"]["final_V"])
        check("e68: rescued flag true", g68["rescued"] is True)
        check("e68: slow plan within 1.2 s", g68["slow_plan"]["sec"] < 1.2,
              "%.3f" % g68["slow_plan"]["sec"])
        check("e68: report rescue table present",
              "| C-local（无慢层） | 0.7706 | 否 |" in md
              and "| C-slow（慢层种子） | 0.9676 | 是 |" in md)

_run_v61_mid(check, table_rows, figdata, md, num)

# ---------------------------------------------------------------- e66 diagnosis
g66 = load("e66_v6_nopose_diag.json")
check("e66: 840 rows", len(g66["rows"]) == 840, str(len(g66["rows"])))
diag = {}
for r in g66["rows"]:
    diag.setdefault((str(int(r["kappa"])), str(int(r["delta"]))), Counter())[r["first_failure"]] += 1
check("e66 k0/d0 exposure 40 centring 25 hard_V 25 none 50",
      diag[("0", "0")]["exposure"] == 40 and diag[("0", "0")]["centring"] == 25
      and diag[("0", "0")]["hard_V"] == 25 and diag[("0", "0")][None] == 50, str(diag[("0", "0")]))
check("e66 k1/d30 exposure 64 centring 38 hard_V 19 none 19",
      diag[("1", "30")]["exposure"] == 64 and diag[("1", "30")]["centring"] == 38
      and diag[("1", "30")]["hard_V"] == 19 and diag[("1", "30")][None] == 19, str(diag[("1", "30")]))
check("e66 k1/d70 exposure 64 centring 52 hard_V 5 none 19",
      diag[("1", "70")]["exposure"] == 64 and diag[("1", "70")]["centring"] == 52
      and diag[("1", "70")]["hard_V"] == 5 and diag[("1", "70")][None] == 19, str(diag[("1", "70")]))
check("e66 first-failure never clearance/sight-line",
      all(k not in (r["first_failure"] or "") for r in g66["rows"]))
rows = table_rows(md, "| κ | 镜型 | 暴露不足 | 居中不足 | 硬 V 不足 | 无可行姿态 |")
check("report diagnosis table found", rows is not None)
if rows:
    ok = True
    for r in rows[2:]:
        if len(r) < 6 or r[0] not in ("0", "1"):
            continue
        k, d = r[0], r[1].rstrip("°")
        c = diag[(k, d)]
        if [int(r[2]), int(r[3]), int(r[4]), int(r[5])] != [c["exposure"], c["centring"], c["hard_V"], c[None]]:
            ok = False
            print("     diag mismatch", k, d, r[2:], c)
    check("report diagnosis table matches e66", ok)

# ---------------------------------------------------------------- fig sidecars
fd = figdata("fig24_v6_scene_definition")
if fd:
    check("fig24 theta 57.652 / alpha 25.592 / delta 30 / beta 20.003",
          abs(fd["theta"] - 57.652) < 1e-3 and abs(fd["alpha"] - 25.592) < 1e-3
          and fd["delta"] == 30.0 and abs(fd["beta"] - 20.003) < 1e-3, str(fd["theta"]))
    check("fig24 target normal is upward (nz=0.9733)",
          abs(fd["normal"][2] - 0.9733) < 1e-3, str(fd["normal"]))
    check("fig24 P_r=(120,70,120)",
          [round(x) for x in fd["pivot"]] == [120, 70, 120], str(fd["pivot"]))
    check("fig24 image-plane projection is (-0.01, 0.10)",
          abs(fd["proj_x"] - (-0.0057)) < 5e-3 and abs(fd["proj_y"] - 0.0998) < 5e-3,
          "(%.4f, %.4f)" % (fd["proj_x"], fd["proj_y"]))
    check("report 1.2.1 projection matches fig24 sidecar",
          ("−0.01" in md or "-0.01" in md) and "0.10" in md)
fd = figdata("fig26_v6_grid_port_scope_kappa")
if fd:
    check("fig26 sidecar has grid_total/grid_counts/grid_first_exposed",
          all(k in fd for k in ("grid_total", "grid_counts", "grid_first_exposed")))
    check("fig26 grid_total == 80", all(v == 80 for k in ("0", "1") for p in fd["grid_total"][k] for d in fd["grid_total"][k][p] for v in [fd["grid_total"][k][p][d]]) )
fd = figdata("fig25_v6_retraction_coupling")
if fd:
    check("fig25 pure kappa1 rho16 active 17 / fixed 6",
          fd["pure"]["1"]["16"]["active_hard"] == 17 and fd["pure"]["1"]["16"]["fixed_hard"] == 6)
fd = figdata("fig28_v6_insertion")
if fd:
    check("fig28 insertion sidecar present", "insertion" in fd)
fd = figdata("fig27_v6_success_failure")
if fd:
    check("fig27 four ports present",
          set(fd.get("cases", [])) == {"U_mid", "U_right", "U_left", "L_low"})
    rd = fd.get("readings", {})
    check("fig27 U_mid V=0.9044 theta=57.652 beta=20.003",
          abs(rd["U_mid"]["V"] - 0.9044) < 1e-3
          and abs(rd["U_mid"]["theta"] - 57.652) < 1e-3
          and abs(rd["U_mid"]["beta"] - 20.003) < 1e-3, str(rd.get("U_mid")))
    check("fig27 U_right V=0.9822 theta=62.964 beta=20.188",
          abs(rd["U_right"]["V"] - 0.9822) < 1e-3
          and abs(rd["U_right"]["theta"] - 62.964) < 1e-3
          and abs(rd["U_right"]["beta"] - 20.188) < 1e-3, str(rd.get("U_right")))
    check("report 7.4 matches fig27 readings",
          "β=20.00°、θ=57.65°、α=25.59°、V=0.9044" in md
          and "β=20.19°、θ=62.96°、α=29.86°、V=0.9822" in md)

# ---------------------------------------------------------------- HTML / DOCX
check("HTML exists", os.path.exists(HTML))
check("DOCX exists", os.path.exists(DOCX))
if os.path.exists(HTML):
    html = io.open(HTML, encoding="utf-8").read()
    check("HTML has 8 embedded images", html.count("data:image/png;base64") == 8,
          str(html.count("data:image/png;base64")))
    check("HTML has no leftover $$", "$$" not in html)
    check("HTML has no leftover \\frac", "\\frac" not in html)
    check("HTML has no U+FFFD", "\ufffd" not in html)
if os.path.exists(DOCX):
    with zipfile.ZipFile(DOCX) as z:
        names = z.namelist()
        media = [n for n in names if n.startswith("word/media/")]
        check("DOCX has 8 images", len(media) == 8, str(len(media)))
        xml = z.read("word/document.xml").decode("utf-8", "replace")
        check("DOCX has no leftover $$", "$$" not in xml)
        check("DOCX has no leftover \\frac", "\\frac" not in xml)
        check("DOCX has no U+FFFD", "\ufffd" not in xml)

# Every embedded raster must equal the exact PNG currently in figures/.
fig_paths = [os.path.normpath(os.path.join(os.path.dirname(MD), p)) for p in all_imgs]
source_sha = {os.path.basename(p): hashlib.sha256(open(p, "rb").read()).hexdigest()
              for p in fig_paths}
if os.path.exists(HTML):
    html = io.open(HTML, encoding="utf-8").read()
    embedded = [base64.b64decode(x) for x in
                re.findall(r"data:image/png;base64,([A-Za-z0-9+/=]+)", html)]
    embedded_sha = [hashlib.sha256(b).hexdigest() for b in embedded]
    check("HTML embedded images equal current figures",
          sorted(embedded_sha) == sorted(source_sha.values()),
          "%d embedded vs %d source" % (len(embedded_sha), len(source_sha)))
    doc_pngs = set()
    with zipfile.ZipFile(DOCX) as z:
        for n in z.namelist():
            if n.startswith("word/media/"):
                try:
                    doc_pngs.add(hashlib.sha256(z.read(n)).hexdigest())
                except Exception:
                    pass
    check("DOCX embedded images equal current figures",
          sorted(doc_pngs) == sorted(source_sha.values()),
          "%d embedded vs %d source" % (len(doc_pngs), len(source_sha)))

print("")
if problems:
    print("FAILED:", len(problems))
    for p in problems:
        print(" -", p)
    raise SystemExit(1)
print("ALL CHECKS PASSED")
