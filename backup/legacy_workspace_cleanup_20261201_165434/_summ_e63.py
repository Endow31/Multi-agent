import json
s = json.load(open("sim/results/e63_v6_insertion_roll.json", encoding="utf-8"))
for de in (0., 30., 70.):
    print("DELTA", de)
    rows = [r for r in s["insertion"] if r["delta"] == de and r["plausible"]]
    for ds in s["ds"]:
        q = [r for r in rows if r["ds"] == ds]
        if q:
            print(" ds", ds, "n", len(q), "V %.3f-%.3f" % (min(r["V"] for r in q), max(r["V"] for r in q)), "theta %.1f-%.1f" % (min(r["theta"] for r in q), max(r["theta"] for r in q)), "depth %.0f-%.0f" % (min(r["depth"] for r in q), max(r["depth"] for r in q)))
print("ROLL")
for de in (0., 30., 70.):
    rr = [r for r in s["roll"] if r["delta"] == de]
    print(" d", de, "n", len(rr))
    for tag in ("aim_der", "aim_raw", "up_der", "up_raw"):
        v = [r[tag] for r in rr]
        print("   ", tag, "n", len(v), "hard", sum(x["hard"] for x in v), "med|roll|", round(sorted(abs(x["inplane"]) for x in v)[len(v)//2], 1), "Vmax", round(max(x["V"] for x in v), 3))
