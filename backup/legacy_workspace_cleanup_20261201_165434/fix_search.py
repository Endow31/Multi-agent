import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''            e = m.evaluate(P, C, port, delta, r, pos, nrm)
            if not np.isfinite(e["V"]):
                continue''','''            if np.linalg.norm(C - target) < 35.0:
                continue
            if m.clearance_along_shaft(P, C, port, r_tissue=3.0) <= 0.0:
                continue
            e = m.evaluate(P, C, port, delta, r, pos, nrm)
            if not np.isfinite(e["V"]):
                continue
            if not np.isfinite(e["depth"]) or e["depth"] < 25.0:
                continue''')
io.open(p,'w',encoding='utf-8').write(s)
print('search constraints')
