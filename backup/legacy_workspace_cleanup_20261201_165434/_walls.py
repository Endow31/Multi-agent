import json
for f in ["e60_v6_grid.json","e61_v6_pure_retraction.json","e62_v6_active_switch.json","e63_v6_insertion_roll.json","e64_v6_closed_loop.json","e65_v6_timing.json","e66_v6_nopose_diag.json","e67_v6_summary.json"]:
    d=json.load(open("sim/results/"+f,encoding="utf-8"))
    print(f, "wall_sec", d.get("wall_sec"), "version", d.get("version"))
