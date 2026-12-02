import json,glob,os
import PIL.Image as Im
for n in ['fig17_v5_scene_definition.png','fig18_v5_success_failure.png','fig19_v5_port_bevel_kappa.png','fig20_v5_roll.png','fig21_v5_insertion.png','fig22_v5_closed_loop.png','fig23_v5_dx_reaim.png']:
    p='figures/'+n
    raw=Im.open(p).info.get('figdata')
    print('\n',n,'has',bool(raw))
    if raw:
        d=json.loads(raw); print({k:d.get(k) for k in ['port','delta','kappa','L','beta','theta','alpha','V','cells','n_ok','firstL'] if k in d})