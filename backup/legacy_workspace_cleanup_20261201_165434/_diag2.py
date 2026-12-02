import json, collections
j = json.load(open("sim/results/e66_v6_nopose_diag.json", encoding="utf-8"))
print("keys", list(j.keys()))
print("rows", len(j["rows"]))
print(collections.Counter((r["kappa"], r["delta"]) for r in j["rows"]))
