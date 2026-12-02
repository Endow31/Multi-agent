import json
d=json.load(open('sim/results/e62_v6_active_switch.json',encoding='utf-8'))
print(d['rows'][0].keys())
print({k:v for k,v in d['rows'][0].items() if k not in ('mesh','curve')})
