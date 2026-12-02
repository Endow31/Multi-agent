import json
d=json.load(open("figures/fig29_v6_roll.png.figdata.json",encoding="utf-8"))
print(json.dumps(d,ensure_ascii=False,indent=1)[:7000])
