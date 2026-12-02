from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
old='''    b0 = np.cos(d) * u + np.sin(d) * w
    c, sn = np.cos(r), np.sin(r)
    b = b0 * c + np.cross(u, b0) * sn + u * (u @ b0) * (1 - c)
    return unit(b)'''
new='''    b0 = -np.cos(d) * u + np.sin(d) * w
    c, sn = np.cos(r), np.sin(r)
    b = b0 * c + np.cross(u, b0) * sn + u * (u @ b0) * (1 - c)
    return unit(b)'''
assert old in s
p.write_text(s.replace(old,new),encoding='utf-8')
print('minus u patched')
