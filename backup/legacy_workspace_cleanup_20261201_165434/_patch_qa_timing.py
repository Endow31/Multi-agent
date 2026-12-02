# -*- coding: utf-8 -*-
from pathlib import Path
p = Path("sim/qa_report_v6.py")
t = p.read_text(encoding="utf-8")
start = t.index('check("e64 C kappa1 slow plan 28.1 s"')
end = t.index('check("e64 C=C-local kappa1"', start)
end = t.index("\n", end) + 1
new = '''def ms_from_cell(s):
    return float(s.replace("**", "").replace("ms/步", "").strip())

def sec_from_cell(s):
    return float(s.replace("**", "").replace(" s", "").replace("s", "").strip())

tbl_c = table_rows(md, "| κ | 梯度估计 | QP 求解 | 安全校验 | 在线总耗时 | 慢层规划 |")
check("report timing table found", tbl_c is not None)
if tbl_c:
    ok = True
    seen = 0
    for r in tbl_c[2:]:
        if len(r) < 6 or r[0] not in ("0", "1"):
            continue
        seen += 1
        k = "kappa" + r[0]
        c = g64["results"][k]["C"]
        want_g = round(1000 * c["timing"]["grad"], 2)
        want_q = round(1000 * c["timing"]["qp"], 2)
        want_v = round(1000 * c["timing"]["verify"], 2)
        want_o = round(1000 * c["online_timing"]["step"], 2)
        want_p = round(c["plan_sec_once"], 2)
        got_g = round(ms_from_cell(r[1]), 2)
        got_q = round(ms_from_cell(r[2]), 2)
        got_v = round(ms_from_cell(r[3]), 2)
        got_o = round(ms_from_cell(r[4]), 2)
        got_p = round(sec_from_cell(r[5]), 2)
        if (got_g, got_q, got_v, got_o, got_p) != (want_g, want_q, want_v, want_o, want_p):
            ok = False
            print("     timing mismatch", k, (got_g, got_q, got_v, got_o, got_p),
                  (want_g, want_q, want_v, want_o, want_p))
        check("report timing kappa%s equals e64 C" % r[0],
              (got_g, got_q, got_v, got_o, got_p) == (want_g, want_q, want_v, want_o, want_p))
    check("report timing table has both kappa rows", seen == 2, "rows=%d" % seen)

rows = table_rows(md, "| κ | 策略 | 硬达标率 | 平均 V | 在线耗时 | 慢层一次规划 |")
check("report closed-loop table found", rows is not None)
if rows:
    parse = {}
    for r in rows[2:]:
        if len(r) >= 6 and r[0] in ("0", "1") and "B" in r[1] or (len(r) >= 6 and r[1].startswith("C")):
            parse[(r[0], r[1].split()[0])] = r
    ok = True
    for (k, m), (succ, meanV) in want.items():
        r = parse.get((k[-1], m))
        if r is None:
            ok = False
            print("     closed row missing", k, m)
            continue
        if abs(num(r[2]) / 100.0 - succ) > 5e-4 or abs(num(r[3]) - meanV) > 5e-4:
            ok = False
            print("     closed mismatch", k, m, r[2:4], (succ, meanV))
        c = g64["results"][k][m]
        want_online = round(1000 * c["online_timing"]["step"], 1)
        got_online = round(ms_from_cell(r[4]), 1)
        if got_online != want_online:
            ok = False
            print("     closed online mismatch", k, m, got_online, want_online)
        if c.get("plan_sec_once", 0.0) > 0:
            want_plan = round(c["plan_sec_once"], 1)
            got_plan = round(sec_from_cell(r[5]), 1)
            if got_plan != want_plan:
                ok = False
                print("     closed plan mismatch", k, m, got_plan, want_plan)
    check("report closed-loop table matches e64", ok)
check("e64 C=C-local kappa1", g64["results"]["kappa1"]["C"]["succ"] == g64["results"]["kappa1"]["C-local"]["succ"])
'''
t = t[:start] + new + t[end:]
p.write_text(t, encoding="utf-8", newline="\n")
print("patched QA timing block")
