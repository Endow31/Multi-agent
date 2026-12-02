import json
d=json.load(open('sim/results/e63_v6_insertion_roll.json',encoding='utf-8'))
print(d.keys())
print('insertion n',len(d['insertion']),'roll n',len(d['roll']))
print('insertion key',d['insertion'][0].keys())
print('roll key',d['roll'][0].keys())
for r in d['roll'][:8]: print(r)
