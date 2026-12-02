from pathlib import Path
p=Path("sim/make_fig_v6_panels.py")
t=p.read_text(encoding="utf-8")
old='b2o0 = g64["results"]["kappa0"]["B2o"].get("plan_sec_once", 0.0) / max(1, g64["results"]["kappa0"]["B2o"].get("nsteps", 20))\nb2o1 = g64["results"]["kappa1"]["B2o"].get("plan_sec_once", 0.0) / max(1, g64["results"]["kappa1"]["B2o"].get("nsteps", 20))'
new='b2o0 = g64["results"]["kappa0"]["B2o"]["online_timing"]["step"]\nb2o1 = g64["results"]["kappa1"]["B2o"]["online_timing"]["step"]'
assert old in t, "old snippet not found"
p.write_text(t.replace(old,new),encoding="utf-8",newline="\n")
print("patched")
