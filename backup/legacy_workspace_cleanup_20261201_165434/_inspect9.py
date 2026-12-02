import json
d=json.load(open("figures/fig29_v6_roll.png.figdata.json",encoding="utf-8"))
for k in d:
    print(k, type(d[k]).__name__)
print("roll key" , d.get("roll"))
print("rolls", {k:v for k,v in d.items() if "roll" in k.lower()})
