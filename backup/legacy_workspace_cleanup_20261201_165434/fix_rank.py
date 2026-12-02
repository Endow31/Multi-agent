import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''            key = (e["V"], e["ctr"], -abs(float(np.degrees(np.arcsin(-u[2]))) - 28.0))''','''            key = (e["usable"], e["ctr"], e["V"], -abs(e["beta"] - 28.0))''')
s=s.replace('''            if e.get("inc_ok_frac", 0.0) < 0.75:
                continue''','''            if e.get("inc_ok_frac", 0.0) < 0.60:
                continue''')
io.open(p,'w',encoding='utf-8').write(s)
print('rank by usable')
