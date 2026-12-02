from PIL import Image
im=Image.open("figures/fig24_v6_scene_definition.png")
print(im.size)
im.crop((100,80,1000,440)).resize((1800,720)).save("figures/_crop_a.png")
im.crop((100,440,1000,560)).resize((1800,240)).save("figures/_crop_e.png")
