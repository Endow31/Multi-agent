import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
old='''    usable_hard = (vis_frac >= MIN_VIS_FRAC and inc_frac >= MIN_INC_FRAC
                   and cover >= MIN_VIS_FRAC * 0.999 and so >= 0.5)'''
new='''    usable_hard = (V >= s5.VSTAR and vis_frac >= MIN_VIS_FRAC
                   and inc_frac >= MIN_INC_FRAC
                   and cover >= MIN_VIS_FRAC * 0.999 and so >= 0.5)'''
assert old in s
s=s.replace(old,new)
io.open(p,'w',encoding='utf-8').write(s)
print('usable_hard now requires V>=Vstar')
