#!/usr/bin/env python3
"""Task C closed-loop: RGB-derived ROI centre replaces geometric O in the controller."""
import json,os,numpy as np
from PIL import Image
from scipy.stats import pearsonr
from gb_closed_loop import gb_case_from_seed,gb_compute_slow
from gb_controller import make_gb_scene
from v7_adaptive import run_adaptive
from flap_scene import FOV_HALF
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(H,'results'); TMP=os.path.join(R,'vision_cl'); os.makedirs(TMP,exist_ok=True)

def img_center(path):
 a=np.asarray(Image.open(path).convert('RGB').resize((320,320))).astype(np.int16); r,g,b=a[...,0],a[...,1],a[...,2]
 duct=(r>100)&(g>80)&(b<r*.65)&(r>b*1.6)&(g>b*1.5)&(np.abs(r-g)<75)
 art=(r>145)&(r>g*1.8)&(r>b*1.8)
 def c(m):
  ys,xs=np.nonzero(m); return (xs.mean()*2,ys.mean()*2) if len(xs)>=15 else None
 cd=c(duct); ca=c(art)
 if cd and ca: return ((cd[0]+ca[0])/2-320)/320, -((cd[1]+ca[1])/2-320)/320
 # fallback: green gallbladder centroid when ducts are occluded
 gbm=(g>45)&(g>r*1.12)&(g>b*1.10); ys,xs=np.nonzero(gbm)
 if len(xs)>=30: return (xs.mean()*2-320)/320, -(ys.mean()*2-320)/320
 return None

def make_hook(port,seed):
 counter={'k':0}
 def hook(sc,pose,ev):
  k=counter['k']; counter['k']+=1
  p=os.path.join(TMP,f'{port}_{seed}_{k}.png')
  sc.render_scope_rgb(pose,p,size=640,draw_overlay=False)
  e=img_center(p); O=np.asarray(ev['roi_centre_mm'],float)
  if e is None: return O
  C=np.asarray(pose['tip'],float); d=O-C; z=max(float(d@pose['axis']),3.0); scale=z*np.tan(np.deg2rad(FOV_HALF))
  return C + scale*(e[0]*np.asarray(pose['right'],float)+e[1]*np.asarray(pose['up'],float))
 return hook

def main():
 rows=[]
 for port in ('L_low','U_mid'):
  for seed in range(5):
   case=gb_case_from_seed(port,seed,kappa=1.,delta=30.,randomise=True); slow=gb_compute_slow(case)
   r=run_adaptive(case,slow,model='B2',use_cbf=True,use_robust_cbf=True,robust_beta=1.0,config_overrides={'f_max':1.5,'eps_safe':.6,'clear_safe_mm':.5},vision_obs_fn=make_hook(port,seed))
   rows.append({'port':port,'seed':seed,'V':r['V'],'cover':r['cover'],'F_peak_N':r['F_peak_N'],'eps_max':r['eps_max'],'hard_ok':bool(r['hard_ok']),'steps':r['steps'],'step_total_ms':r['step_total_ms']})
   print(port,seed,'V',round(r['V'],3),'hard',r['hard_ok'],'Fp',round(r['F_peak_N'],2))
 json.dump({'task':'TaskC RGB closed loop','rows':rows},open(os.path.join(R,'v7_vision_closed_loop.json'),'w'),ensure_ascii=False,indent=2)
 md=['# RGB visual closed loop (5 seeds / port)','','| Port | Seed | V | hard | F_peak (N) | eps_max |','|---|---:|---:|---|---:|---:|']
 for x in rows: md.append(f"| {x['port']} | {x['seed']} | {x['V']:.3f} | {x['hard_ok']} | {x['F_peak_N']:.3f} | {x['eps_max']:.3f} |")
 open(os.path.join(R,'v7_vision_closed_loop.md'),'w').write('\n'.join(md)+'\n')
 print('saved')
if __name__=='__main__': main()
