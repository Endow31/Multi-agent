import io
p='sim/exp_v5_grid.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''                        row.update(V=float(best["V"]), visible=float(best["visible"]),''','''                        row.update(V=float(best["V"]), visible=float(best["visible"]),
                                   roll_sign=float(best["roll"]),
                                   inplane_roll=float(best["inplane_roll"]),
                                   roll_pen=float(best["roll_pen"]),''')
io.open(p,'w',encoding='utf-8').write(s)
print('grid stores inplane roll')
