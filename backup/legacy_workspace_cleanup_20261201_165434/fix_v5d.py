import io
p = r"sim/metrics_v5.py"
s = io.open(p, encoding="utf-8").read()
old = '''        beta=float(np.degrees(np.arcsin(abs(sc.shaft(C)[2])))),'''
new = '''        beta=float(np.degrees(np.arcsin(abs(sc.shaft(C)[2])))),  # elevation above horizontal'''
assert old in s
io.open(p, "w", encoding="utf-8", newline="\n").write(s.replace(old, new, 1))
print("metrics beta documented")
