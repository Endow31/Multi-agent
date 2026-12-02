import json
for f in ["fig24_v6_scene_definition.png.figdata.json","fig25_v6_retraction_coupling.png.figdata.json","fig26_v6_grid_port_scope_kappa.png.figdata.json","fig27_v6_success_failure.png.figdata.json","fig28_v6_insertion.png.figdata.json","fig29_v6_roll.png.figdata.json","fig30_v6_closed_loop.png.figdata.json"]:
    d=json.load(open("figures/"+f,encoding="utf-8"))
    print("="*18,f)
    print(json.dumps(d,ensure_ascii=False,indent=1)[:3500])
