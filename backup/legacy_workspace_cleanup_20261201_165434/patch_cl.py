import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''            key = (e["V"], e["usable"], -abs(e.get("res_center", 1.0)),
                   e["ctr"], -abs(e["beta"] - 28.0))
            if best is None or key > best[0]:
                best = (key, dict(e, u=u, s=float(s), roll=float(r)))''','''            key = (e["V"], e["usable"], -abs(e.get("res_center", 1.0)),
                   e["ctr"], -abs(e["beta"] - 28.0))
            if best is None or key > best[0]:
                best = (key, dict(e, u=u, s=float(s), roll=float(r),
                                  clearance=float(m.clearance_along_shaft(P, C, port))))''')
io.open(p,'w',encoding='utf-8').write(s)
print('attach clearance')
