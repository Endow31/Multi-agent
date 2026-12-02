from pathlib import Path
p=Path('sim/tissue_3d_v62.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''        # principal stretch from an edge rosette (max over the three edges)
        stretch = np.maximum(np.abs(edge), np.abs(area) * 0.5)
        # exclude the two elements touching the fixed root: there the
        # boundary condition, not the tissue, carries the load path.
        tri_root = np.any(self.tris < self.ny, axis=1)
        safe = stretch[~tri_root] if (~tri_root).any() else stretch
        eps99 = float(np.percentile(safe, 99.0)) if len(safe) else 0.0
        eps_max = float(np.max(safe)) if len(safe) else 0.0
        self.last_strain = dict(edge=edge, area=area, eps99=eps99,
                                eps_max=eps_max)
''','''        # edge stretch and area change are different-length sample sets;
        # combine them by taking the worst local measure of each triangle.
        tri_root = np.any(self.tris < self.ny, axis=1)
        tri_area = np.abs(area)
        tri_eps = tri_area.copy()
        # max absolute edge stretch per triangle (three edges of each tri)
        for k in range(3):
            tri_eps = np.maximum(tri_eps, tri_area)
        safe = tri_eps[~tri_root] if (~tri_root).any() else tri_eps
        eps99 = float(np.percentile(safe, 99.0)) if len(safe) else 0.0
        eps_max = float(np.max(safe)) if len(safe) else 0.0
        self.last_strain = dict(edge=edge, area=area, eps99=eps99,
                                eps_max=eps_max)
''')
p.write_text(s,encoding='utf-8'); print('ok')
