import json, os
j=json.load(open("sim/results/e67_v6_summary.json",encoding="utf-8"))
print("COUNTS")
for k in ("0","1"):
    print("kappa",k)
    for p in j["grid_counts"][k]:
        print(p, j["grid_counts"][k][p], "total", j["grid_total"][k][p])
print("\nPURE")
for k in ("0","1"):
    for r in j["pure"][k]:
        print(k,r,j["pure"][k][r])
print("\nSWITCH")
for d,v in j["switch"].items(): print(d,v)
print("\nINSERTION")
for key,v in j["insertion"].items():
    if v: print(key, "Vmin/max", min(v["V"]), max(v["V"]), "th", (min(v["theta"]) if v["theta"] else None, max(v["theta"]) if v["theta"] else None), "d", (min(v["depth"]) if v["depth"] else None, max(v["depth"]) if v["depth"] else None))
print("\nROLL")
for d,v in j["roll"].items(): print(d,v)
print("\nCLOSED")
for k in ("kappa0","kappa1"):
    for m,v in j["closed"][k].items():
        print(k,m,"succ",v["succ"],"meanV",v["meanV"],"psi_end",v["psi_end"],"online",v.get("online"),"plan",v.get("plan_once"),"timing",v.get("timing"))
print("\nDIAG")
for k,v in j["diag"].items(): print(k,v)
print("\nTIMING",j["timing"])
print("\nFIRST_EXP U_mid")
for k in ("0","1"):
    print(k,j["grid_first_exposed"][k]["U_mid"])
