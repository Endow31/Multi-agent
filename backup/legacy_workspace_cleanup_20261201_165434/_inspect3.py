import json
d=json.load(open("sim/results/e63_v6_insertion_roll.json",encoding="utf-8"))
print("insertion first", d["insertion"][0])
print("roll first", d["roll"][0])
print("insertion last", d["insertion"][-1])
print("roll last", d["roll"][-1])
print("keys insertion", list(d["insertion"][0]))
print("keys roll", list(d["roll"][0]))
e=json.load(open("sim/results/e64_v6_closed_loop.json",encoding="utf-8"))
for k in e["results"]:
    for m in e["results"][k]:
        v=e["results"][k][m]
        print("CL",k,m,{q:v.get(q) for q in ("succ","meanV","psi_end","rho_ref","definition","qp_iters")})
print("wall",e["wall_sec"])
a=json.load(open("sim/results/e62_v6_active_switch.json",encoding="utf-8"))
for dx in a["dx"]:
    rr=[r for r in a["rows"] if r["dx"]==dx]
    Vs=[r["V"] for r in rr if r["V"] is not None]
    print("SW",dx,"exposed",sum(1 for r in rr if r["exposed"]>=1.0),"hard",sum(1 for r in rr if r["usable_hard"]),"meanV",sum(Vs)/len(Vs) if Vs else None,"n",len(rr))
