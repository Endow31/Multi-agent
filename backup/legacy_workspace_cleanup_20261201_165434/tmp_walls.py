import json,glob,os
for p in sorted(glob.glob('sim/results/e5*_v5*.json')):
    d=json.load(open(p,encoding='utf-8'))
    print(os.path.basename(p), d.get('wall_sec'), len(d.get('rows',[])))