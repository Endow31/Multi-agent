import json, numpy as np
e = json.load(open("sim/results/e60_v6_grid.json", encoding="utf-8"))
s = json.load(open("sim/results/e62_v6_active_switch.json", encoding="utf-8"))
i = json.load(open("sim/results/e63_v6_insertion_roll.json", encoding="utf-8"))
p = json.load(open("sim/results/e61_v6_pure_retraction.json", encoding="utf-8"))
c = json.load(open("sim/results/e64_v6_closed_loop.json", encoding="utf-8"))
t = json.load(open("sim/results/e65_v6_timing.json", encoding="utf-8"))
print("GRID by port/delta/kappa exposed & hard")
for k in (0.,1.):
  for pn in ("U_mid","U_left","U_right","L_low"):
    for de in (0.,30.,70.):
      rows=[r for r in e["rows"] if r["port"]==pn and r["kappa"]==k and r["delta"]==de]
      exp=sum(r["exposed"]>=.9 for r in rows); hard=sum(r["usable_hard"] for r in rows)
      best=max(rows,key=lambda r:-1 if r["V"] is None else r["V"])
      print("%-7s d%2.0f k%1.0f exp %2d hard %2d bestV %s" % (pn,de,k,exp,hard,"NA" if best["V"] is None else "%.3f"%best["V"]))
print("SWITCH")
for dx in s["dx"]:
  rows=[r for r in s["rows"] if r["dx"]==dx]
  print(dx,"exp",sum(r["exposed"]>=.9 for r in rows),"hard",sum(r["usable_hard"] for r in rows),"bestV",max([r["V"] for r in rows if r["V"] is not None] or [0]))
print("PURE")
for k in (0.,1.):
  for rho in p["rho"]:
    rows=[r for r in p["rows"] if r["kappa"]==k and r["rho"]==rho]
    print(k,rho,"activeHard",sum(r["active"] and r["active"]["usable_hard"] for r in rows),"fixedHard",sum(r["fixed"] and r["fixed"]["usable_hard"] for r in rows),"firstExp",next((r["psi"] for r in rows if r["exposed"]>=.9),None),"maxExp",max(r["exposed"] for r in rows))
print("ROLL")
for de in (0.,30.,70.):
  rr=[r for r in i["roll"] if r["delta"]==de]
  print(de, {tag:(len([r for r in rr if r[tag]["hard"]]),round(float(np.median([abs(r[tag]["inplane"]) for r in rr])),1)) for tag in ("aim_der","aim_raw","up_der","up_raw")})
print("INSERTION plausible ranges")
for de in (0.,30.,70.):
  for ds in i["ds"]:
    rr=[r for r in i["insertion"] if r["delta"]==de and r["ds"]==ds and r["plausible"]]
    if rr: print(de,ds,len(rr),round(min(r["V"] for r in rr),3),round(max(r["V"] for r in rr),3),round(min(r["theta"] for r in rr),1),round(max(r["theta"] for r in rr),1),round(min(r["depth"] for r in rr),1),round(max(r["depth"] for r in rr),1))
print("CLOSED")
for k in ("kappa1","kappa0"):
  print(k,{m:(round(100*v["succ"],1),round(v["meanV"],3),round(1000*v["timing"]["grad"],1),round(1000*v["timing"]["qp"],1),round(1000*v["timing"]["verify"],1),round(1000*v["timing"]["step"],1)) for m,v in c["results"][k].items()})
print("TIMING p50/p99", t["p50_end_to_end_ms"], t["p99_end_to_end_ms"])
