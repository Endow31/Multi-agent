import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
old='''        mat = material_frame(P, ROI0)
        t_srf = _closest_material_point(P, ROI0) + float(standoff) * mat.n
        n_srf = mat.n'''
new='''        mat = material_frame(P, ROI0)
        # The lumen-facing side of the lifted sheet is its underside.  When
        # the free edge at high x rises, the top face turns towards -x (away
        # from a scope on the +x side) while the underside turns towards the
        # scope.  That underside is the surface a surgeon actually inspects.
        n_srf = -mat.n
        t_srf = _closest_material_point(P, ROI0) + float(standoff) * n_srf'''
assert old in s
io.open(p,'w',encoding='utf-8').write(s.replace(old,new))
print('underside normal')
