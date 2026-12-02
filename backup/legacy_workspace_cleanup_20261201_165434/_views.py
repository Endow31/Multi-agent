from PIL import Image
import os
names = ["fig25_v6_retraction_coupling.png","fig26_v6_grid_port_scope_kappa.png","fig27_v6_success_failure.png","fig28_v6_insertion.png","fig29_v6_roll.png","fig30_v6_closed_loop.png"]
for n in names:
    im = Image.open(os.path.join("figures",n))
    w,h = im.size
    s = min(1.0, 1600.0/w)
    im.resize((int(w*s), int(h*s)), Image.LANCZOS).save(os.path.join("figures","_view_"+n))
    print(n, im.size, "->", int(w*s), int(h*s))
