import io
p='sim/exp_v5_grid.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('LS = [0, 8, 16, 20, 24, 28, 32, 36, 40, 44]\nKAPPAS = [0.0, 0.5, 1.0]','LS = [0, 8, 16, 20, 24, 28, 32, 36, 40, 44]\nKAPPAS = [0.0, 1.0]')
s=s.replace('''                        row.update(V=float(best["V"]), visible=float(best["visible"]),
                                   theta=(None if best["theta"] is None else float(best["theta"])),
                                   alpha=float(best["alpha"]), depth=float(best["depth"]),
                                   ctr=float(best["ctr"]), roll=float(best["roll"]),
                                   roll_eff=float(best["roll_eff"]),
                                   standoff=float(best["standoff"]), beta=float(best["beta"]),
                                   tip=np.asarray(best["tip"], float).tolist(),
                                   axis=np.asarray(best["axis"], float).tolist(),
                                   shaft=np.asarray(best["shaft"], float).tolist(),
                                   s=float(best["s"]),
                                   clearance=float(__import__("metrics_v5").clearance_along_shaft(P, best["tip"], port)))''','''                        row.update(V=float(best["V"]), visible=float(best["visible"]),
                                   cover=float(best["cover"]), vis_frac=float(best["vis_frac"]),
                                   usable_hard=bool(best["usable_hard"]),
                                   inc_ok_frac=float(best["inc_ok_frac"]),
                                   theta=(None if best["theta"] is None else float(best["theta"])),
                                   theta_max=(None if best["theta_max"] is None else float(best["theta_max"])),
                                   alpha=float(best["alpha"]), depth=float(best["depth"]),
                                   ctr=float(best["ctr"]), res_center=float(best["res_center"]),
                                   roll=float(best["roll"]), roll_eff=float(best["roll_eff"]),
                                   standoff=float(best["standoff"]), beta=float(best["beta"]),
                                   tip=np.asarray(best["tip"], float).tolist(),
                                   axis=np.asarray(best["axis"], float).tolist(),
                                   shaft=np.asarray(best["shaft"], float).tolist(),
                                   s=float(best["s"]), clearance=float(best["clearance"]))''')
io.open(p,'w',encoding='utf-8').write(s)
print('patched exp grid')
