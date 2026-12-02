from pathlib import Path
p=Path('sim/scene_v6.py'); s=p.read_text(encoding='utf-8')
s=s.replace('q = np.clip(1.0 + (T[:, 0] - x_max) / float(span), 0.0, 1.0)','q = np.minimum(1.0, 1.0 + (T[:, 0] - x_max) / float(span))')
p.write_text(s,encoding='utf-8',newline='\n')
print('patched')
