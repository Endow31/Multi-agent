import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''            if e["depth"] > 130.0:
                continue''','''            if e["depth"] > 130.0:
                continue
            if e.get("inc_ok_frac", 0.0) < 0.75:
                continue''')
io.open(p,'w',encoding='utf-8').write(s)
print('fov/inc gate')
