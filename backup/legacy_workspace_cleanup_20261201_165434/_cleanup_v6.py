# -*- coding: utf-8 -*-
from pathlib import Path
root = Path.cwd().resolve()
names = [
    "figures/fig28_v6_insertion_roll.png",
    "figures/fig28_v6_insertion_roll.png.figdata.json",
    "figures/fig29_v6_active_switch.png",
    "figures/fig29_v6_active_switch.png.figdata.json",
    "figures/_crop_a.png", "figures/_crop_e.png", "figures/_crop_fov.png",
    "figures/_crop_p.png", "figures/_crop28b.png", "figures/_crop28c.png",
    "figures/_crop24a.png", "figures/_crop24c.png", "figures/_crop24d.png",
    "figures/_tmp25a.png", "figures/_tmp25b.png", "figures/_tmp25c.png",
    "figures/_tmp25d.png", "figures/_view_fig24.png",
    "figures/_view_fig25_v6_retraction_coupling.png",
    "figures/_view_fig26_v6_grid_port_scope_kappa.png",
    "figures/_view_fig27_v6_success_failure.png",
    "figures/_view_fig28_v6_insertion.png", "figures/_view_fig29_v6_roll.png",
    "figures/_view_fig30_v6_closed_loop.png",
    "report/_v6sections/_sec4a.md", "report/_v6sections/_sec4b.md",
    "report/_v6sections/_sec7a.md", "report/_v6sections/_sec7b.md",
    "report/_v6sections_TEMP.md", "report/_docx_input.md",
]
removed = []
for name in names:
    p = (root / name).resolve()
    if root not in p.parents:
        raise SystemExit("outside workspace: " + str(p))
    if p.is_file():
        p.unlink()
        removed.append(name)
print("removed", len(removed))
for name in removed:
    print(" ", name)
