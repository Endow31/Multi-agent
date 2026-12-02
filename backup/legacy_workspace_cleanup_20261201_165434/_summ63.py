import json, statistics
j=json.load(open("sim/results/e63_v6_insertion_roll.json",encoding="utf-8"))
print("INSERTION SUMMARY")
for d in (0,30,70):
  for ds in (-60,-40,-20,0,20,40):
    rows=[r for r in j["insertion"] if r["delta"]==d and r["ds"]==ds and r["V"] is not None]
    vs=[r["V"] for r in rows]; th=[r["theta"] for r in rows if r["theta"] is not None]; dep=[r["depth"] for r in rows if r["depth"] is not None]
    if vs:
      ths=("%.1f-%.1f"%(min(th),max(th))) if th else "n/a"
      dps=("%.1f-%.1f"%(min(dep),max(dep))) if dep else "n/a"
      print("%2d ds=%+3d n=%d V med %.3f min %.3f max %.3f | th %s | d %s"%(d,ds,len(vs),statistics.median(vs),min(vs),max(vs),ths,dps))
    else:
      print("%2d ds=%+3d no fit"%(d,ds))
print("\nROLL")
for d in (0,30,70):
  rows=[r for r in j["roll"] if r["delta"]==d]
  for m in ("aim_raw","aim_der","up_der"):
    vs=[r[m]["V"] for r in rows]; hs=sum(r[m]["hard"] for r in rows); ar=[abs(r[m]["inplane"]) for r in rows]
    print("%2d %-8s n=%d hard=%d Vmed=%.3f roll_med=%.1f"%(d,m,len(rows),hs,statistics.median(vs),statistics.median(ar)))
