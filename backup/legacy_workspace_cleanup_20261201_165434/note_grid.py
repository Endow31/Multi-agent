import io
p='sim/exp_v5_grid.py'
s=io.open(p,encoding='utf-8').read()
if 'dense_fallback' not in s:
 s=s.replace('''                                             require_hard=True) if sep.mean() >= 0.90 else None''','''                                             require_hard=True) if sep.mean() >= 0.90 else None''')
io.open(p,'w',encoding='utf-8').write(s)
print('grid already uses reflection')
