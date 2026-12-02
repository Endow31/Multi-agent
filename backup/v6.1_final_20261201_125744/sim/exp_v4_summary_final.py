# -*- coding: utf-8 -*-
"""E49: assemble v4 headline summary from e40/e42/e43/e44/e45/e46/e47/e48."""
import json, os
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,"results")
def L(name): return json.load(open(os.path.join(RES,name),encoding="utf-8"))
g40=L("e40_grid.json"); g42=L("e42_exposure.json"); g43=L("e43_fixed_pose.json")
g44=L("e44_kappa.json"); g45=L("e45_fixed_per_dx.json"); g46=L("e46_fixed_sweep.json")
g47=L("e47_window.json"); g48=L("e48_closed_loop.json")
VSTAR=g40["Vstar"]
# best fixed rig by n_ok then meanV
best_key=max(g40["results"], key=lambda k:(g40["results"][k]["n_ok"],g40["results"][k]["meanV"]))
# fixed-pose best over all rigs
best_rig=max(g43["results"], key=lambda k:(g43["results"][k]["best_fixed"]["n_ok"],g43["results"][k]["best_fixed"]["meanV"]))
out=dict(version="v4.0",generated="2026-11-29",Vstar=VSTAR,
         ports=g40["ports"],deltas=g40["deltas"],L=g40["L"],dx=g40["dx"],
         grid=dict(per_rig={k:dict(port=v["port"],delta=v["delta"],n_ok=v["n_ok"],meanV=v["meanV"]) for k,v in g40["results"].items()},
                   best_key=best_key,best=g40["results"][best_key]),
         exposure=dict(need=g42["need"],rows=[dict(L=r["L"],dx=r["dx"],exposed=r["exposed"],
                                                  clear_max=r["clear_max"]) for r in g42["rows"]]),
         fixed_pose=dict(summary=g43["summary"],best_rig=best_rig,
                         best=g43["results"][best_rig]["best_fixed"],
                         nominal=g43["results"][best_rig]["nominal"],
                         reaim=g43["results"][best_rig]["reaim"]),
         kappa={k:dict(n_ok=v["n_ok"],meanV=v["meanV"]) for k,v in g44["results"].items()},
         per_dx={k:dict(dx=v["dx"],n_ok=v["n_ok"],meanV=v["meanV"],firstL=v["firstL"],
                        C=v["C"],roll=v["roll"],rows=v["rows"]) for k,v in g45["results"].items()},
         fixed_sweep={k:dict(dx=v["dx"],Vmax=v["Vmax"],firstL=v["firstL"],
                             rows=[dict(L=r["L"],V=r["V"],theta=r["theta"],alpha=r["alpha"],exposed=r["exposed"]) for r in v["rows"]]) for k,v in g46["results"].items()},
         windows=dict(mechanical=g47["mechanical_window"],
                      rows=[dict(key=r["key"],dx=r["dx"],visual=r["visual_windows"],joint=r["joint_windows"],
                                 Vmax=r["Vmax"],firstL=r["firstL"]) for r in g47["rows"]]),
         closed_loop={k:dict(succ=v["succ"],meanV=v["meanV"],Lend=v["Lend"],churn=v["churn"]) for k,v in g48["results"].items()},
         closed_loop_rows={k:v["rows"] for k,v in g48["results"].items()})
json.dump(out,open(os.path.join(RES,"e49_v4_summary.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("best fixed rig",best_rig,out["grid"]["per_rig"][best_rig])
print("best fixed pose",best_rig,out["fixed_pose"]["best"]["n_ok"],out["fixed_pose"]["best"]["meanV"])
print("reaim",out["fixed_pose"]["reaim"]["n_ok"],out["fixed_pose"]["reaim"]["meanV"])
print("B3",g43["summary"]["B3_repo"])
print("kappa",out["kappa"])
print("windows")
for r in out["windows"]["rows"]: print(" ",r)
print("closed",out["closed_loop"])
