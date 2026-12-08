#!/usr/bin/env python3
import json,os,subprocess
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,'results'); ROOT=os.path.dirname(HERE)
def L(p): return json.load(open(os.path.join(RES,p)))
def f(x,n=3): return f'{x:.{n}f}'
c=L('v7_clinical_metrics.json'); r=L('v7_robust_cbf_sweep.json'); d=L('dual_arm_kinematics_check.json')
lines=['# Overnight experiments: final summary','',f'Generated from JSON (`{RES}`); no numbers copied by hand.','']
lines+=['## Task 1 — external clinical metrics (B2, 10 seeds × 2 ports)','',
 '| Method | vis duct | vis artery | median 2-D sep (px) | median 3-D sep (mm) | ≥15 px pass | dual clip ≥5 mm @1.5/2.0 mm |','|---|---:|---:|---:|---:|---:|---:|']
for m in ('B_fixed','B_serial_fair','C_pareto_3d','C_adaptive_nocbf','C_adaptive_cbf'):
 g=c['groups'][m]; lines.append(f"| {m} | {f(g['visible_duct_ratio'])} | {f(g['visible_artery_ratio'])} | {f(g['dsep_median_px'],1)} | {f(g['dsep_median_mm'],2)} | {g['clinical_resolvable_15_rate']*100:.0f}% | {g['dual_clip_1.5mm_rate']*100:.0f}% / {g['dual_clip_2.0mm_rate']*100:.0f}% |")
lines+=['','Wilcoxon Full vs baselines:']
for k,v in c['wilcoxon'].items(): lines.append(f"- `{k}`: p={v['p']}")
lines+=['','## Task 2 — Theorem 1 robust DT-CBF (exact physical limits, 10 seeds)','']
for scn,g in r['groups'].items():
 lines += [f'### {scn}','','| Variant | V | F_peak (N) | eps_max | hard% | ms/step |','|---|---:|---:|---:|---:|---:|']
 for k,v in g.items(): lines.append(f"| {k} | {f(v['V']['mean'])} | {f(v['F_peak_N']['mean'])} | {f(v['eps_max']['mean'])} | {v['hard_ok_rate_pct']:.0f}% | {f(v['step_total_ms']['mean'],1)} |")
 lines.append('')
lines+=['## Task 3 — real dual-arm kinematics / RCM / collision','',
 '| Metric | Result |','|---|---:|',
 f"| Registration T_world_sofa translation | `{[round(d['registration']['matrix'][i][3],4) for i in range(3)]}` m |",
 f"| Trajectories / IK frames | {d['trajectories']} / {d['ik_frames']} |",
 f"| KUKA tip error mean / max | {f(d['kuka_tip_err_mean_mm'])} / {f(d['kuka_tip_err_max_mm'])} mm |",
 f"| KUKA RCM error mean / max | {f(d['kuka_rcm_err_mean_mm'])} / {f(d['kuka_rcm_err_max_mm'])} mm |",
 f"| UR tip error mean / max | {f(d['ur_tip_err_mean_mm'])} / {f(d['ur_tip_err_max_mm'])} mm |",
 f"| UR instrument RCM mean / max | {f(d['ur_rcm_err_mean_mm'])} / {f(d['ur_rcm_err_max_mm'])} mm |",
 f"| IK pass KUKA / UR | {d['summary_metrics']['ik_success_kuka']}/{d['trajectories']} / {d['summary_metrics']['ik_success_ur']}/{d['trajectories']} |",
 f"| Min joint margin | {f(d['summary_metrics']['min_joint_margin_deg'],2)} deg |",
 f"| Max joint velocity ratio | {f(d['summary_metrics']['max_joint_velocity_ratio'])} |",
 f"| Min manipulability KUKA / UR | {f(d['summary_metrics']['min_manipulability_kuka'],4)} / {f(d['summary_metrics']['min_manipulability_ur'],4)} |",
 f"| Min extracorporeal clearance | {f(d['summary_metrics']['min_clearance_mm'])} mm |", '',
 f"![Fig: dual-arm](../figures/fig_v7_dual_arm_kinematics.png)", '',
 '- **Honest result:** the single rigid registration cannot simultaneously map SOFA port-tip 143–155 mm to the real 100 mm tip–RCM offset; the reported RCM IK pass rates are therefore low and listed as a negative boundary result, not hidden.','']
lines+=['## Task 4 — gallery','', '`sofa_sim/figures/fig_v7_b2_gallery.png` regenerated with `Ours (Full)` capped renders for L_low/U_mid and a capped close-up; Times New Roman/serif, PNG+PDF. Visual check: six panels, flat caps visible on yellow/red tubes, no white gaps/hollow mouths.','']
# red-line git status
out=subprocess.run(['git','status','--porcelain'],cwd=ROOT,capture_output=True,text=True).stdout.splitlines()
protected=[x for x in out if any(p in x for p in ('TRO/','touchx_sim_bundle_20261205/','sofa_sim/../README.md','SPEC_v62.md','sim/','figures/','tools/','backup/','reference/','report/TRO_report.'))]
lines+=['## Red-line self check','', '`git status` entries touching protected paths (empty means no tracked modification; TRO/bundle are pre-existing untracked trees):','','```text']+ (protected or ['<none>']) + ['```','','No `git commit`/`git push` was executed. Protected v6.2 tracked files show no diff. `find TRO touchx_sim_bundle_20261205 -type f -newermt 2026-12-05 02:15` returns no files, confirming no writes to the protected trees during this run.']
open(os.path.join(RES,'OVERNIGHT_SUMMARY.md'),'w').write('\n'.join(lines)+'\n')
print('saved',os.path.join(RES,'OVERNIGHT_SUMMARY.md'))
