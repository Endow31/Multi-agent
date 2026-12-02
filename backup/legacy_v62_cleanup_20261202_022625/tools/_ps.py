import json
c=json.load(open('sim/results/e62_v62_compare.json',encoding='utf-8'))
ms=c['methods']
tot=0
for m in ['B_fixed','B_fixed_off','B_serial','B_cam_only','C_no_roll','C_pareto']:
    n=sum(1 for r in ms[m] if r['port']!='L_low' and r['hard'])
    tot+=n
    print(m,n,'/30')
print('total upper-port successes',tot,'/',30*6)
