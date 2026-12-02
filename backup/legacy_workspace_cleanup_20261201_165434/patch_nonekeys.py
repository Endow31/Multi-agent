import io
p='sim/exp_v5_grid.py'
s=io.open(p,encoding='utf-8').read()
old='''                        row.update(V=None, visible=None, theta=None, alpha=None,
                                   depth=None, ctr=None, roll=None, roll_eff=None,
                                   standoff=None, beta=None, tip=None, axis=None,
                                   shaft=None, s=None, clearance=None)'''
new='''                        row.update(V=None, visible=None, cover=None, vis_frac=None,
                                   usable_hard=False, inc_ok_frac=None,
                                   theta=None, theta_max=None, alpha=None,
                                   depth=None, ctr=None, res_center=None,
                                   roll=None, roll_eff=None, standoff=None,
                                   beta=None, tip=None, axis=None, shaft=None,
                                   s=None, clearance=None)'''
assert old in s
s=s.replace(old,new)
io.open(p,'w',encoding='utf-8').write(s)
print('fixed None row keys')
