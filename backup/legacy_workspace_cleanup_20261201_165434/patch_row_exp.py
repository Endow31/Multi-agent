import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''        x_used = fixed if mode in ("B0", "B1", "B2") else x
        rows.append(dict(k=k, dx=float(dx), x=[float(v) for v in x_used],''','''        x_used = fixed if mode in ("B0", "B1", "B2") else x
        rows.append(dict(k=k, dx=float(dx), x=[float(v) for v in x_used],
                         exposed=None if e is None else float(e.get("exposed", float("nan"))),''')
io.open(p,'w',encoding='utf-8').write(s)
print('rows record exposed')
