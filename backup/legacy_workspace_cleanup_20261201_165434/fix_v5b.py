import io
p = r"sim/scene_v5.py"
s = io.open(p, encoding="utf-8").read()
old = '''        _, n = mat.apply(t)'''
new = '''        _, n_flap = mat.apply(t)
        n = unit((1.0 - lam) * np.array([0.0, 0.0, 1.0]) + lam * n_flap)'''
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("normal blending added")
