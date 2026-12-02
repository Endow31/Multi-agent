from PIL import Image
import os
for n in ["fig27_v6_success_failure.png","fig30_v6_closed_loop.png"]:
    im = Image.open(os.path.join("figures",n)); w,h=im.size; s=min(1.0,1500.0/w)
    im.resize((int(w*s),int(h*s)), Image.LANCZOS).save(os.path.join("figures","_view_"+n))
