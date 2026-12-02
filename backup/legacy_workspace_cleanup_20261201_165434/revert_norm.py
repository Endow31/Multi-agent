import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
new='''        # The cavity-facing side of the lifted sheet is the surface a surgeon
        # inspects.  Take the material normal and orient it towards the open
        # cave (world +z), not blindly to -z: the latter turned every kappa=1
        # patch into a back-face that no downward-looking scope could pass.
        n_srf = mat.n if mat.n[2] >= 0.0 else -mat.n
'''
old='''        # The lumen-facing side of the lifted sheet is its underside.  When
        # the free edge at high x rises, the top face turns towards -x (away
        # from a scope on the +x side) while the underside turns towards the
        # scope.  That underside is the surface a surgeon actually inspects.
        n_srf = -mat.n
'''
assert new in s
s=s.replace(new,old)
io.open(p,'w',encoding='utf-8').write(s)
print('restored cavity-side normal')
