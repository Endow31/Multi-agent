import json, os
for name in ["e62_v62_timing.json", "e62_v62_tradeoff.json", "e62_v62_trajectory.json"]:
    d = json.load(open(os.path.join("sim", "results", name), encoding="utf-8"))
    print("="*20, name, "keys:", list(d))
    for k, v in d.items():
        if isinstance(v, (str, int, float, bool)) or v is None:
            print(k, "=", v)
    if name.endswith("timing.json"):
        print(json.dumps(d, ensure_ascii=False, indent=2))
    if name.endswith("tradeoff.json"):
        print(json.dumps(d.get("summary", d.get("scenes", {})), ensure_ascii=False, indent=2)[:8000])
    if name.endswith("trajectory.json"):
        for rk, rv in d.get("runs", {}).items():
            print(rk, "n=", len(rv), "first", rv[0].get("V"), rv[0].get("F"), "last", rv[-1].get("V"), rv[-1].get("F"), rv[-1].get("cover"), rv[-1].get("theta"))
