import os,numpy as np
from gb_closed_loop import gb_case_from_seed,gb_compute_slow
from gb_controller import make_gb_scene,case_pose0
HERE=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(HERE,'results','renders'); os.makedirs(R,exist_ok=True)
case=gb_case_from_seed('L_low',1,kappa=1.0,delta=30.0,randomise=True); slow=gb_compute_slow(case)
sc=make_gb_scene(case,slow['best']['xy_mm'],presettle=True); pose=case_pose0(case)
sc.settle_to(np.array([-20.0,0.0,30.0]),max_steps=30,min_steps=8,f_tol=2e-3)
# update GB visual
with sc.root.CoupledAnatomy.GallbladderFEM.Visual.gb_ogl.position.writeable() as p:
 p[:]=np.asarray(sc.gb_mo.position.value)
sc._sync_visuals()
ev=sc.evaluate_scope(pose,with_clearance=True)
out=os.path.join(R,'gb_over_ours_v7.png'); sc.render_scope_rgb(pose,out,size=760,draw_overlay=True,label_text=f'L_low | over-retraction | cov={ev["cover"]:.2f} V={ev["V"]:.2f} F={ev["F_r"]:.2f}N')
print(out,ev['cover'],ev['V'],ev['F_r']); sc.close()
