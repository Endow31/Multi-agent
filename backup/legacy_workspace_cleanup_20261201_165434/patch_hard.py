import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''                beta_range=(20.0, 35.0), derotate=True):''','''                beta_range=(20.0, 35.0), derotate=True, require_hard=False):''')
s=s.replace('''            if e.get("inc_ok_frac", 0.0) < 0.60:
                continue''','''            if e.get("inc_ok_frac", 0.0) < m.MIN_INC_FRAC:
                continue
            if require_hard and not e.get("usable_hard", False):
                continue''')
io.open(p,'w',encoding='utf-8').write(s)
print('added require_hard option')
