import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''        beta=float(np.degrees(np.arcsin(abs(sc.shaft(C)[2])))),  # elevation above horizontal
        res_mean=mean_res, ctr=ctr_score, V=V,''','''        beta=float(np.degrees(np.arcsin(abs(sc.shaft(C)[2])))),  # elevation above horizontal
        res_mean=mean_res, res_center=float(res[res.size//2]) if res.size else float("nan"),
        ctr=ctr_score, V=V,''')
io.open(p,'w',encoding='utf-8').write(s)
print('added res_center')
