import json, pprint
for f in ["e62_v6_active_switch.json","e64_v6_closed_loop.json","e66_v6_nopose_diag.json"]:
    print("="*25, f)
    d=json.load(open("sim/results/"+f,encoding="utf-8"))
    print("keys", list(d))
    for k,v in d.items():
        if isinstance(v,list):
            print(k, "list", len(v), "first:")
            pprint.pp(v[0] if v else None)
        elif isinstance(v,dict):
            print(k, "dict keys", list(v)[:20])
            for kk in list(v)[:2]:
                print(" ", kk, "=>")
                pprint.pp(v[kk] if not isinstance(v[kk],dict) else {q:v[kk][q] for q in list(v[kk])[:8]})
        else:
            print(k, "=", v)
