import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('res_center=float(res[res.size//2]) if res.size else float("nan"),','res_center=float(g["res"][g["res"].size//2]) if g["res"].size else float("nan"),')
io.open(p,'w',encoding='utf-8').write(s)
print('fixed')
