from pathlib import Path
p=Path('sim/flap_v5.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''_REST = s5.mesh(0.0).reshape(NX, NY, 3)''','''def _rest_grid():
    i, j = np.meshgrid(np.arange(NX), np.arange(NY), indexing="ij")
    x = i * LX / (NX - 1)
    y = -HY + j * 2 * HY / (NY - 1)
    z = ZFLOOR + (-ZFLOOR) * (1.0 - x / LX) ** 2
    return np.stack([x, y, z], axis=-1)


_REST = _rest_grid()''')
p.write_text(s,encoding='utf-8')
print('rest grid local')
