import io
p='sim/exp_v5_roll.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''                         horizon_deg=float(e_m["roll"]),''','''                         horizon_deg=float(e_m["roll"]),
                         inplane_deg=float(e_m["inplane_roll"]),''')
io.open(p,'w',encoding='utf-8').write(s)
print('ok')
