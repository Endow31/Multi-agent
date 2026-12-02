import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
old='''    usable_hard = (V >= s5.VSTAR and vis_frac >= MIN_VIS_FRAC
                   and inc_frac >= MIN_INC_FRAC
                   and cover >= MIN_VIS_FRAC * 0.999 and so >= 0.5)'''
new='''    usable_hard = (V >= s5.VSTAR and vis_frac >= MIN_VIS_FRAC
                   and inc_frac >= MIN_INC_FRAC
                   and cover >= MIN_VIS_FRAC * 0.999 and so >= 0.5)
    # An "air" view of an unexposed bed is not an exposure.  Without this an
    # unexposed L=0 state with V=0.0 could still pass the geometry gates,
    # which silently inflated success counts in the first e50/e51 drafts.
    usable_hard = usable_hard and (point_mask is None or float(np.mean(point_mask)) >= 0.90)'''
assert old in s
s=s.replace(old,new)
io.open(p,'w',encoding='utf-8').write(s)
print('patched exposure gate')
