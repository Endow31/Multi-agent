import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''        for b in np.linspace(22.0, 34.0, 7):
            for az in np.linspace(az0 - 18, az0 + 18, 9):
                for s in np.linspace(90, 220, 14):
                    for L in (24.0, 30.0, 36.0, 44.0):
                        for roll in np.linspace(-180, 180, 9):''','''        for b in np.linspace(23.0, 34.0, 5):
            for az in np.linspace(az0 - 15, az0 + 15, 7):
                for s in np.linspace(100, 220, 7):
                    for L in (24.0, 32.0, 40.0, 44.0):
                        for roll in (-180.0, -120.0, -60.0, 0.0, 60.0, 120.0):''')
io.open(p,'w',encoding='utf-8').write(s)
print('coarsened B0 grid')
