import json
d = json.load(open("sim/results/e64_v6_closed_loop.json", encoding="utf-8"))
print(d["results"]["kappa1"]["B0"]["timing"])
print(d["results"]["kappa1"]["C"]["timing"])
print(d["results"]["kappa1"]["B2o"]["timing"])
