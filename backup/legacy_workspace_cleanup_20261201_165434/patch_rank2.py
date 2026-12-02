import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''            key = (e["V"], e["usable"], e["ctr"], -abs(e["beta"] - 28.0))''','''            key = (e["V"], e["usable"], -abs(e.get("res_center", 1.0)),
                   e["ctr"], -abs(e["beta"] - 28.0))''')
io.open(p,'w',encoding='utf-8').write(s)
print('search rank uses centre res')
