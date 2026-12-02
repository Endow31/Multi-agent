import json
j=json.load(open("sim/results/e67_v6_summary.json",encoding="utf-8"))
print("ROLL")
for d,v in j["roll"].items(): print(d,v)
print("TIMING",j["timing"])
for k in ("kappa0","kappa1"):
  print(k)
  for m in ("B0","B1","B2","B2o","B3","C","C-local"):
    v=j["closed"][k][m]
    print(m, round(v["succ"],3), round(v["meanV"],3), "plan",round(v.get("plan_once",0),3), "online_ms", round(1000*v.get("online",{}).get("step",0),2))
