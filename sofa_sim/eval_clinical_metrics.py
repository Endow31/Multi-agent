#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Task 1: external clinical metrics for B2 (2-D duct/artery separation + 5 mm clip windows).

These metrics are NOT part of the controller objective.  Final states are
reconstructed from the frozen main-comparison JSONL (baselines) or replayed with
run_adaptive(record_trajectory=True) (adaptive methods).
"""
from __future__ import annotations
import json, os, sys, math
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from scipy.stats import wilcoxon, rankdata

from gb_closed_loop import gb_case_from_seed, gb_compute_slow
from gb_controller import make_gb_scene, case_pose0
from gallbladder_scene import ray_hit_triangles, FOV_HALF, THETA_MAX
from flap_scene import scope_pose
from v7_adaptive import run_adaptive

HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,'results')
OUT=os.path.join(RES,'v7_clinical_metrics.json'); MD=os.path.join(RES,'v7_clinical_metrics_table.md')
F=791.1; CX,CY=640.0,360.0
METHODS=('B_fixed','B_serial_fair','C_pareto_3d','C_adaptive_nocbf','C_adaptive_cbf')
PORTS=('L_low','U_mid'); SEEDS=range(10)

def pdist_px(points, pose):
    C=np.asarray(pose['tip'],float); n=np.asarray(pose['axis'],float)
    r=np.asarray(pose['right'],float); u=np.asarray(pose['up'],float)
    d=points-C; z=d@n
    zs=np.maximum(z,3.0)
    return np.column_stack([CX+F*(d@r)/zs, CY-F*(d@u)/zs])

def visibility(sc, points, pose):
    C=np.asarray(pose['tip'],float); n=np.asarray(pose['axis'],float)
    right=np.asarray(pose['right'],float); up=np.asarray(pose['up'],float)
    gb=np.asarray(sc.read_mechanics()['gb_points_mm'],float); tris=gb[sc.surface_tris]
    d=points-C; rng=np.linalg.norm(d,axis=1); dirs=d/np.maximum(rng[:,None],1e-9)
    z=d@n; rad=np.hypot(d@right,d@up)/np.maximum(z,3.0)/np.tan(np.deg2rad(FOV_HALF))
    fov=(z>3.0)&(rad<=1.0)
    occ=ray_hit_triangles(C,dirs,tris,t_max=np.maximum(rng-0.25,0.1))
    nrm=np.tile(np.array([0.,0.,1.]),(len(points),1))
    theta=np.degrees(np.arccos(np.clip((-dirs*nrm).sum(1),-1,1)))
    return fov & (~occ) & (theta<=THETA_MAX), rng

def point_clear(points, tris):
    tree=cKDTree(np.vstack(tris)); dd,_=tree.query(points,k=1); return dd

def max_run(points, mask, min_len_mm):
    # contiguous visible/clear points; max 3-D chain length
    idx=np.flatnonzero(mask); best=0.0; i=0
    while i < len(idx):
        j=i
        while j+1<len(idx) and idx[j+1]==idx[j]+1: j+=1
        seg=points[idx[i:j+1]]
        if len(seg)>1:
            L=float(np.sum(np.linalg.norm(np.diff(seg,axis=0),axis=1)))
            if L>=min_len_mm: best=max(best,L)
        i=j+1
    return best

def clinical_for_state(sc, pose, ev):
    gb=np.asarray(ev['gb_points_mm'],float); calot=np.asarray(ev['calot_points_mm'],float)
    tris=gb[sc.surface_tris]; liver=sc.liver_verts_mm[sc.liver_tris]
    duct=calot[sc.duct_idx]; art=calot[sc.artery_idx]
    vd,_=visibility(sc,duct,pose); va,_=visibility(sc,art,pose)
    pd=pdist_px(duct,pose); pa=pdist_px(art,pose)
    dp=pd[vd]; ap=pa[va]
    if len(dp) and len(ap):
        dist=cdist(dp,ap); minpx=float(dist.min()); medpx=float(np.median(dist))
    else: minpx=medpx=float('nan')
    if vd.sum() and va.sum():
        n=np.asarray(pose['axis'],float)
        diff=duct[vd][:,None,:]-art[va][None,:,:]
        diff=diff-(diff@n)[...,None]*n
        dd=np.linalg.norm(diff,axis=2); min3=float(dd.min()); med3=float(np.median(dd))
    else: min3=med3=float('nan')
    # clip windows: for each vessel, require visible + clearance to GB/liver/other vessel
    other_d=np.full(len(duct),np.inf); other_a=np.full(len(art),np.inf)
    if va.any(): other_d=cdist(duct,art[va]).min(1)
    if vd.any(): other_a=cdist(art,duct[vd]).min(1)
    gb_tree=cKDTree(tris.reshape(-1,3)); liver_tree=cKDTree(liver.reshape(-1,3))
    gd,_=gb_tree.query(duct); ld,_=liver_tree.query(duct)
    ga,_=gb_tree.query(art); la,_=liver_tree.query(art)
    out={}
    for th in (1.5,2.0):
        md=max_run(duct, vd & (np.minimum(np.minimum(gd,ld),other_d)>=th),5.0)
        ma=max_run(art, va & (np.minimum(np.minimum(ga,la),other_a)>=th),5.0)
        out[f'clip_duct_{th:.1f}mm']=md; out[f'clip_artery_{th:.1f}mm']=ma
        out[f'dual_clip_{th:.1f}mm']=bool(md>=5.0 and ma>=5.0)
    return {
        'dsep_min_px':round(minpx,3),'dsep_median_px':round(medpx,3),
        'dsep_min_mm':round(min3,3),'dsep_median_mm':round(med3,3),
        'visible_duct_ratio':round(float(vd.mean()),4),'visible_artery_ratio':round(float(va.mean()),4),
        'clinical_resolvable_10':bool(vd.mean()>=.8 and va.mean()>=.8 and medpx>=10),
        'clinical_resolvable_15':bool(vd.mean()>=.8 and va.mean()>=.8 and medpx>=15),
        'clinical_resolvable_20':bool(vd.mean()>=.8 and va.mean()>=.8 and medpx>=20),
        **out,
    }

def state_from_baseline(row):
    case=gb_case_from_seed(row['port'],int(row['seed']),kappa=1.0,delta=30.0,randomise=True)
    slow=gb_compute_slow(case); sc=make_gb_scene(case,slow['best']['xy_mm'],presettle=True)
    x=np.asarray(row['x_final'],float); sc.settle_to(x[:3],max_steps=30,min_steps=7,f_tol=2e-3)
    pose=scope_pose(row['port'],float(x[3]),float(x[4]),float(x[5]),roll=float(x[6]),delta=30.0)
    return case,slow,sc,pose

def state_from_adaptive(case,slow,r):
    sc=make_gb_scene(case,slow['best']['xy_mm'],presettle=True)
    t=r['trajectory'][-1]
    with sc.gb_mo.position.writeable() as p: p[:]=t['gb']
    with sc.calot_mo.position.writeable() as p: p[:]=t['calot']
    with sc.grasper_mo.position.writeable() as p: p[:]=t['grasper']
    sc._sync_visuals()
    pose=t['pose']; ev=sc.evaluate_scope(pose,with_clearance=True)
    return sc,pose,ev

def wilcox(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float); d=a-b
    if np.allclose(d,0): return {'p':1.0,'median_diff':0.0,'pairs':len(a)}
    if len(a)<5: return {'p':None,'median_diff':None,'pairs':len(a)}
    try: p=float(wilcoxon(a,b,zero_method='wilcox',alternative='two-sided').pvalue)
    except Exception: p=None
    return {'p':p,'median_diff':float(np.median(d)),'pairs':len(a)}

def main():
    base=[json.loads(l) for l in open(os.path.join(RES,'gb_compare.jsonl'),encoding='utf-8')]
    rows=[]
    for port in PORTS:
        for m in ('B_fixed','B_serial_fair','C_pareto_3d'):
            for s in SEEDS:
                r=next((q for q in base if q['method']==m and q['port']==port and int(q['seed'])==s and abs(float(q.get('kappa',1))-1)<1e-9),None)
                if r is None: continue
                case,slow,sc,pose=state_from_baseline(r); ev=sc.evaluate_scope(pose,with_clearance=True)
                rec={'port':port,'seed':s,'method':m,'V':r.get('V'),'cover':r.get('cover'),'hard_ok':r.get('hard_ok'),'final_scope_pose':{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in pose.items()}}
                rec.update(clinical_for_state(sc,pose,ev)); rows.append(rec); sc.close()
                print(port,m,s,'sep',rec['dsep_median_px'],'dual',rec['dual_clip_2.0mm'])
        for m,usecbf in (('C_adaptive_nocbf',False),('C_adaptive_cbf',True)):
            for s in SEEDS:
                case=gb_case_from_seed(port,s,kappa=1.0,delta=30.0,randomise=True); slow=gb_compute_slow(case)
                r=run_adaptive(case,slow,model='B2',use_cbf=usecbf,record_trajectory=True)
                sc,pose,ev=state_from_adaptive(case,slow,r)
                rec={'port':port,'seed':s,'method':m,'V':r['V'],'cover':r['cover'],'hard_ok':r['hard_ok'],'final_scope_pose':{k:(v.tolist() if isinstance(v,np.ndarray) else v) for k,v in pose.items()}}
                rec.update(clinical_for_state(sc,pose,ev)); rows.append(rec); sc.close()
                print(port,m,s,'sep',rec['dsep_median_px'],'dual',rec['dual_clip_2.0mm'])
    groups={}
    for m in METHODS:
        rr=[x for x in rows if x['method']==m]
        if not rr: continue
        groups[m]={k:float(np.nanmean([x[k] for x in rr])) for k in ('dsep_min_px','dsep_median_px','dsep_min_mm','dsep_median_mm','visible_duct_ratio','visible_artery_ratio')}
        for k in ('clinical_resolvable_10','clinical_resolvable_15','clinical_resolvable_20','dual_clip_1.5mm','dual_clip_2.0mm'):
            groups[m][k+'_rate']=float(np.mean([bool(x[k]) for x in rr]))
        for k in ('clip_duct_1.5mm','clip_artery_1.5mm','clip_duct_2.0mm','clip_artery_2.0mm'):
            groups[m][k+'_mean_mm']=float(np.mean([x[k] for x in rr]))
    tests={}
    for other in ('B_fixed','B_serial_fair','C_pareto_3d'):
        for metric in ('dsep_median_px','dsep_median_mm','clip_duct_2.0mm','clip_artery_2.0mm'):
            a=[x[metric] for x in rows if x['method']=='C_adaptive_cbf']
            b=[x[metric] for x in rows if x['method']==other]
            tests[f'C_adaptive_cbf_vs_{other}|{metric}']=wilcox(a,b)
    out={'task':'Task1 clinical external metrics','benchmark':'B2','ports':list(PORTS),'seeds':list(SEEDS),'f_px':F,'image_wh':[1280,720],'rows':rows,'groups':groups,'wilcoxon':tests,
         'definitions':{'resolvable':'both visible ratios >=0.8 and median 2-D separation >= threshold px','dual_clip':'both vessels have a continuous >=5 mm visible/clear segment','clearance':'nearest vertex to GB/liver/other vessel >= threshold'}}
    with open(OUT,'w',encoding='utf-8') as f: json.dump(out,f,ensure_ascii=False,indent=2,default=lambda o: o.tolist() if isinstance(o,np.ndarray) else bool(o) if isinstance(o,np.bool_) else str(o))
    lines=['# External clinical metrics (B2, kappa=1, 30 deg)','','| Method | Vis duct | Vis artery | min sep px | median sep px | median sep mm | 15 px pass | dual clip 1.5 mm | dual clip 2.0 mm |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for m in METHODS:
        g=groups.get(m)
        if not g: continue
        lines.append(f"| {m} | {g['visible_duct_ratio']:.3f} | {g['visible_artery_ratio']:.3f} | {g['dsep_min_px']:.1f} | {g['dsep_median_px']:.1f} | {g['dsep_median_mm']:.2f} | {g['clinical_resolvable_15_rate']*100:.0f}% | {g['dual_clip_1.5mm_rate']*100:.0f}% | {g['dual_clip_2.0mm_rate']*100:.0f}% |")
    lines += ['','Wilcoxon (Full vs baseline):']+[f"- {k}: p={v['p']}" for k,v in tests.items()]
    open(MD,'w',encoding='utf-8').write('\n'.join(lines)+'\n')
    print('[saved]',OUT,MD)

if __name__=='__main__': main()
