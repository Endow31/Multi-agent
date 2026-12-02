import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''    V = cover * q_ctr * so * ((1.0 - horizon_weight) + horizon_weight * roll_pen)
    usable_hard = (vis_frac >= MIN_VIS_FRAC and inc_frac >= MIN_INC_FRAC
                   and cover >= MIN_VIS_FRAC * 0.999 and so >= 0.5)''','''    V_geom = cover * q_ctr * so
    V = V_geom * ((1.0 - horizon_weight) + horizon_weight * roll_pen)
    usable_hard = (vis_frac >= MIN_VIS_FRAC and inc_frac >= MIN_INC_FRAC
                   and cover >= MIN_VIS_FRAC * 0.999 and so >= 0.5)''')
s=s.replace('''        res_mean=mean_res, res_center=float(g["res"][g["res"].size//2]) if g["res"].size else float("nan"),
        ctr=ctr_score, V=V,''','''        res_mean=mean_res, res_center=float(g["res"][g["res"].size//2]) if g["res"].size else float("nan"),
        ctr=ctr_score, V=V, V_geom=V_geom,''')
io.open(p,'w',encoding='utf-8').write(s)
print('V_geom added')
