#!/usr/bin/env python3
import os, numpy as np
from gb_closed_loop import gb_case_from_seed, gb_compute_slow
from gb_controller import make_gb_scene
from v7_adaptive import run_adaptive
HERE=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(HERE,'results','renders'); os.makedirs(R,exist_ok=True)
for port,seed in (('L_low',1),('U_mid',1)):
 case=gb_case_from_seed(port,seed,kappa=1.0,delta=30.0,randomise=True); slow=gb_compute_slow(case)
 r=run_adaptive(case,slow,model='B2',use_cbf=True,record_trajectory=True)
 t=r['trajectory'][-1]
 sc=make_gb_scene(case,slow['best']['xy_mm'],presettle=True)
 with sc.gb_mo.position.writeable() as p: p[:]=t['gb']
 with sc.calot_mo.position.writeable() as p: p[:]=t['calot']
 with sc.grasper_mo.position.writeable() as p: p[:]=t['grasper']
 ogl=sc.root.CoupledAnatomy.GallbladderFEM.Visual.gb_ogl
 with ogl.position.writeable() as p: p[:]=t['gb']
 sc._sync_visuals()
 ev=sc.evaluate_scope(t['pose'],with_clearance=True)
 out=os.path.join(R,f'gb_{port}_ours_v7.png')
 sc.render_scope_rgb(t['pose'],out,size=760,draw_overlay=True,label_text=f'{port} | Ours (Full) | cov={ev["cover"]:.2f} V={ev["V"]:.2f}')
 print(out,'cover',ev['cover'],'V',ev['V'])
 sc.close()
