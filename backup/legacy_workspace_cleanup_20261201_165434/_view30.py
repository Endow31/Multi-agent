from PIL import Image
im = Image.open("figures/fig30_v6_closed_loop.png"); w,h=im.size; s=min(1.0,1500.0/w)
im.resize((int(w*s),int(h*s)), Image.LANCZOS).save("figures/_view_fig30_v6_closed_loop.png")
print(w,h)
