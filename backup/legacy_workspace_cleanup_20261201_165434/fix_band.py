import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''            if not np.isfinite(e["depth"]) or e["depth"] < 25.0:
                continue
            key = (e["V"], e["ctr"], -abs(float(np.degrees(np.arcsin(-u[2]))) - 28.0))''','''            if not np.isfinite(e["depth"]) or e["depth"] < 35.0:
                continue
            if e["depth"] > 130.0:
                continue
            key = (e["V"], e["ctr"], -abs(float(np.degrees(np.arcsin(-u[2]))) - 28.0))''')
io.open(p,'w',encoding='utf-8').write(s)
print('depth band in search')
