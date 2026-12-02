from pathlib import Path
p=Path('sim/make_fig_v5_success_failure.py'); t=p.read_text(encoding='utf-8')
t=t.replace('α 弧线为 x–z 平面投影，只帮助读方向；图中 α 数值取自三维杆轴与三维视线的夹角。θ 为镜尖→目标的视 线与目标法向 n_O 的夹角。','α 弧线为 x–z 平面投影，只帮助读方向；图中 α 数值取自三维杆轴与三维视线的夹角。θ 为镜尖→目标的视线与目标法向 n_O 的夹角。')
t=t.replace('u=np.array([C[0]-PORT[0],C[2]-PORT[2]],float); w=np.array([t[0]-C[0],t[2]-C[2]],float)\n        flat(ax,(C[0],C[2]),u,w,8,F.NAVY,1.2,"α=%.0f°（3D）"%r["alpha"],off=-5,fsize=6.8)','u=np.array([C[0]-PORT[0],C[2]-PORT[2]],float); w=np.array([t[0]-C[0],t[2]-C[2]],float)\n        flat(ax,(C[0],C[2]),u,w,11,F.NAVY,1.2,"α=%.0f°（3D）"%r["alpha"],off=3,fsize=6.8)')
p.write_text(t,encoding='utf-8')
print('ok', 'α 弧线' in t, '视 线' in t)