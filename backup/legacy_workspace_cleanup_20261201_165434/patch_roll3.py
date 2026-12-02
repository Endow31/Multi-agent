import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
old='''    p = s5.unit(p)
    return float(np.arctan2(up @ np.cross(up, n), up @ p))'''
new='''    p = s5.unit(p)
    return float(np.arctan2(p @ right, p @ up))'''
assert old in s
s=s.replace(old,new)
io.open(p,'w',encoding='utf-8').write(s)
print('fixed inplane roll math')
