import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
# C-local must skip seed and use mode branch similar to default
s=s.replace('''            if mode == "C":
                x = coarse_L_seed(x, port, dx, tacc)''','''            if mode == "C":
                x = coarse_L_seed(x, port, dx, tacc)''')
# ensure main loop includes C-local in printing names fine
io.open(p,'w',encoding='utf-8').write(s)
print('ok')
