import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('KAPPA = 1.0','KAPPA = float(os.environ.get("V5_KAPPA", "1.0"))')
s=s.replace('''              open(os.path.join(RES, "e55_v5_closed_loop.json"), "w", encoding="utf-8"),''','''              open(os.path.join(RES, "e55_v5_closed_loop%s.json" %
                                ("" if abs(KAPPA-1.0) < 1e-9 else "_k0")), "w", encoding="utf-8"),''')
s=s.replace('print("wrote e55_v5_closed_loop.json")','print("wrote e55_v5_closed_loop%s.json" % ("" if abs(KAPPA-1.0) < 1e-9 else "_k0"))')
io.open(p,'w',encoding='utf-8').write(s)
print('kappas selectable')
