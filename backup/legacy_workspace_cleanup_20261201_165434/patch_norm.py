import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
old='''    if P is None or lam <= 0.0:
        t, n = t_bed, n_bed
    else:
        mat = material_frame(P, ROI0)
        # The lumen-facing side of the lifted sheet is its underside.  When
        # the free edge at high x rises, the top face turns towards -x (away
        # from a scope on the +x side) while the underside turns towards the
        # scope.  That underside is the surface a surgeon actually inspects.
        n_srf = -mat.n
        t_srf = _closest_material_point(P, ROI0) + float(standoff) * n_srf
        t = (1.0 - lam) * t_bed + lam * t_srf
        n = unit((1.0 - lam) * n_bed + lam * n_srf)
'''
new='''    if P is None or lam <= 0.0:
        t, n = t_bed, n_bed
    else:
        mat = material_frame(P, ROI0)
        # The cavity-facing side of the lifted sheet is the surface a surgeon
        # inspects.  Take the material normal and orient it towards the open
        # cave (world +z), not blindly to -z: the latter turned every kappa=1
        # patch into a back-face that no downward-looking scope could pass.
        n_srf = mat.n if mat.n[2] >= 0.0 else -mat.n
        t_srf = _closest_material_point(P, ROI0) + float(standoff) * n_srf
        t = (1.0 - lam) * t_bed + lam * t_srf
        n = unit((1.0 - lam) * n_bed + lam * n_srf)
'''
assert old in s
s=s.replace(old,new)
io.open(p,'w',encoding='utf-8').write(s)
print('patched target normal')
