import io
p='sim/exp_v5_summary.py'
t=io.open(p,encoding='utf-8').read()
old = '                s = [r for r in rows if r["port"] == p and r["delta"] == de and r["kappa"] == k\\n                     and r["L"] >= 16]'
new = '                s = [r for r in rows if r["port"] == p and r["delta"] == de and r["kappa"] == k and r["L"] >= 16]'
assert old in t, 'pattern missing'
t = t.replace(old, new)
io.open(p,'w',encoding='utf-8',newline='\n').write(t)