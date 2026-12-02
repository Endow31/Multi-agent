# -*- coding: utf-8 -*-
# v6.1 QA: fair closed loop, self-consistent timing, and non-convex rescue.
import json, os

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sim", "results")

def load(name):
    with open(os.path.join(RES, name), encoding="utf-8") as fh:
        return json.load(fh)

def run(check, table_rows, figdata, md, num):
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
