from PIL import Image
im = Image.open("figures/fig25_v6_retraction_coupling.png")
im.crop((0,0,1660,861)).resize((830,430)).save("figures/_tmp25a.png")
im.crop((1660,0,3321,861)).resize((830,430)).save("figures/_tmp25b.png")
im.crop((0,861,1660,1723)).resize((830,431)).save("figures/_tmp25c.png")
im.crop((1660,861,3321,1723)).resize((830,431)).save("figures/_tmp25d.png")
