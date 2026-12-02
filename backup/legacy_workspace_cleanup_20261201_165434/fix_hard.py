import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''        res_mean=mean_res, ctr=ctr_score, V=V,
        usable=float(usable_pt.mean()),''','''        res_mean=mean_res, ctr=ctr_score, V=V,
        usable=float(usable_pt.mean()),
        usable_hard=float(np.mean(vis & g["inc_ok"] & (~occ))),''')
io.open(p,'w',encoding='utf-8').write(s)
print('usable_hard')
