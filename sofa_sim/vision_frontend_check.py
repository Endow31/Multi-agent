#!/usr/bin/env python3
"""Task C: lightweight RGB front-end prototype on SOFA 30-deg scope renders."""
import json,os,time,numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import binary_opening,binary_closing,label
from scipy.stats import pearsonr
from gb_closed_loop import gb_case_from_seed,gb_compute_slow
from gb_controller import make_gb_scene
from v7_adaptive import run_adaptive
from flap_scene import FOV_HALF
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(H,'results'); FD=os.path.join(R,'vision_frames'); os.makedirs(FD,exist_ok=True)
PORTS=('L_low','U_mid'); SEEDS=range(5)

def masks(rgb):
 a=np.asarray(rgb).astype(np.int16); r,g,b=a[...,0],a[...,1],a[...,2]
 green=(g>45)&(g>r*1.12)&(g>b*1.10)
 yellow=(r>85)&(g>65)&(b<r*.72)&(r>b*1.4)&(g>b*1.3)&(np.abs(r-g)<85)
 red=(r>70)&(r>g*1.45)&(r>b*1.40)
 return {'gb':green,'duct':yellow,'artery':red}

def centroid(m):
 ys,xs=np.nonzero(m)
 if len(xs)<20: return None
 return float(xs.mean()),float(ys.mean()),float(len(xs))

def true_center(ev,pose):
 C=np.asarray(pose['tip'],float); O=np.asarray(ev['roi_centre_mm'],float)
 d=O-C; z=max(float(d@pose['axis']),3.0); k=z*np.tan(np.deg2rad(FOV_HALF))
 return float((d@pose['right'])/k),float((d@pose['up'])/k)

def disturb(img,rng,level):
 a=np.asarray(img).astype(np.float32)
 a*= (1.0+level*0.25*rng.uniform(-1,1))
 # glare patch
 pil=Image.fromarray(np.clip(a,0,255).astype(np.uint8)); dr=ImageDraw.Draw(pil,'RGBA')
 if level>=1:
  cx,cy=rng.integers(120,520,2); dr.ellipse((cx-35,cy-20,cx+35,cy+20),fill=(255,255,255,int(115+80*level)))
 a=np.asarray(pil).astype(np.float32)
 if level>=2: a+=rng.normal(0,8*level,a.shape)
 return Image.fromarray(np.clip(a,0,255).astype(np.uint8))

def main():
 rows=[]; frames=[]
 for port in PORTS:
  for seed in SEEDS:
   case=gb_case_from_seed(port,seed,kappa=1.,delta=30.,randomise=True); slow=gb_compute_slow(case)
   r=run_adaptive(case,slow,model='B2',use_cbf=True,record_trajectory=True)
   tr=r['trajectory']; pick=np.linspace(0,len(tr)-1,15).round().astype(int)
   for j,ii in enumerate(pick):
    t=tr[ii]; sc=make_gb_scene(case,slow['best']['xy_mm'],presettle=True)
    with sc.gb_mo.position.writeable() as p: p[:]=t['gb']
    with sc.calot_mo.position.writeable() as p: p[:]=t['calot']
    with sc.grasper_mo.position.writeable() as p: p[:]=t['grasper']
    ogl=sc.root.CoupledAnatomy.GallbladderFEM.Visual.gb_ogl
    with ogl.position.writeable() as p: p[:]=t['gb']
    sc._sync_visuals()
    raw=f'{FD}/{port}_s{seed}_{j}.png'; sc.render_scope_rgb(t['pose'],raw,size=640,draw_overlay=False)
    sc.close(); rgb=Image.open(raw).convert('RGB'); rng=np.random.default_rng(seed*100+j)
    level=(j%3)
    img=disturb(rgb,rng,level)
    t0=time.perf_counter(); small=img.resize((320,320)); m=masks(small); ms=(time.perf_counter()-t0)*1000
    cg=centroid(m['gb']); cd=centroid(m['duct']); ca=centroid(m['artery'])
    if cg: cg=(cg[0]*2,cg[1]*2,cg[2])
    if cd: cd=(cd[0]*2,cd[1]*2,cd[2])
    if ca: ca=(ca[0]*2,ca[1]*2,ca[2])
    ex,ey=true_center(t['ev'],t['pose']); true_px=(640*(.5-.5*ex),640*(.5-.5*ey))
    rec={'port':port,'seed':seed,'frame':j,'disturbance':level}
    if cd and ca:
     rec['e_x_vis']=((cd[0]+ca[0])/2-320)/320; rec['e_y_vis']=((cd[1]+ca[1])/2-320)/320
     rec['sep_px_vis']=float(np.hypot(cd[0]-ca[0],cd[1]-ca[1]))
     rec['duct_area']=cd[2]; rec['artery_area']=ca[2]
    rec['e_x_true']=ex; rec['e_y_true']=ey; rec['ms']=ms
    if cg: rec['gb_area']=cg[2]
    rows.append(rec); frames.append({'rgb':raw,'disturbed':f'{FD}/{port}_s{seed}_{j}_dist.png','mask':m})
    img.save(frames[-1]['disturbed'])
 # metrics
 def arr(k): return np.array([x[k] for x in rows if k in x],float)
 pairs=[(x['e_x_vis'],x['e_x_true']) for x in rows if 'e_x_vis' in x]
 pairs+= [(x['e_y_vis'],x['e_y_true']) for x in rows if 'e_y_vis' in x]
 if pairs:
  a=np.array([p[0] for p in pairs]); b=np.array([p[1] for p in pairs])
  mae=float(np.mean(np.abs(a-b))); rmse=float(np.sqrt(np.mean((a-b)**2))); r=float(pearsonr(a,b)[0]) if len(a)>2 else None
 else: mae=rmse=r=None
 out={'task':'TaskC RGB frontend','n_frames':len(rows),'mae':mae,'rmse':rmse,'pearson_r':r,'mean_ms':float(np.mean([x['ms'] for x in rows])),
      'pct_under_5ms':float(np.mean([x['ms']<5 for x in rows])*100),'rows':rows}
 json.dump(out,open(os.path.join(R,'v7_vision_frontend_check.json'),'w'),ensure_ascii=False,indent=2)
 md=['# RGB vision front-end prototype','',f'- frames: {len(rows)}',f'- e_x/e_y MAE: {mae:.4f}, RMSE: {rmse:.4f}, Pearson r: {r}',
     f'- mean per-frame time: {out["mean_ms"]:.2f} ms; <5 ms: {out["pct_under_5ms"]:.0f}%','',
     '| Port | Seed | Frame | Disturb. | visual sep (px) | true center (px) | ms |','|---|---:|---:|---:|---:|---|---:|']
 for x in rows[:40]:
  md.append(f"| {x['port']} | {x['seed']} | {x['frame']} | {x['disturbance']} | {x.get('sep_px_vis',float('nan')):.1f} | ({640*(.5-.5*x['e_x_true']):.0f},{640*(.5-.5*x['e_y_true']):.0f}) | {x['ms']:.2f} |")
 open(os.path.join(R,'v7_vision_frontend_summary.md'),'w').write('\n'.join(md)+'\n')
 print('[saved]',mae,rmse,r,out['mean_ms'],out['pct_under_5ms'])
if __name__=='__main__': main()
