from PIL import Image
im = Image.open("figures/fig24_v6_scene_definition.png"); w,h=im.size; s=min(1.0,1500.0/w)
im.resize((int(w*s),int(h*s)), Image.LANCZOS).save("figures/_view_fig24.png"); print(w,h)
