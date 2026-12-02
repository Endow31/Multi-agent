import json
d = json.load(open("sim/results/e63_v6_insertion_roll.json", encoding="utf-8"))
for de in (0., 30., 70.):
    print("DELTA", de)
    for ds in d["ds"]:
        rr = [r for r in d["insertion"] if r["delta"] == de and r["ds"] == ds]
        pp = [r for r in rr if r["plausible"]]
        print(" ds", ds, "n", len(rr), "plaus", len(pp), (round(min(r["V"] for r in pp),3), round(max(r["V"] for r in pp),3), round(min(r["theta"] for r in pp),1), round(max(r["theta"] for r in pp),1), round(min(r["depth"] for r in pp),1), round(max(r["depth"] for r in pp),1)) if pp else None)
    rr = [r for r in d["roll"] if r["delta"] == de]
    print(" roll rows", len(rr), {tag: (sum(r[tag]["hard"] for r in rr), round(float(sum(abs(r[tag]["inplane"]) for r in rr)/len(rr)),1)) for tag in ("aim_der","aim_raw","up_der","up_raw")})
