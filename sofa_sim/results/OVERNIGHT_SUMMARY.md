# Overnight experiments: final summary

Generated from JSON (`/home/endow/projects/Multi-agent/sofa_sim/results`); no numbers copied by hand.

## Task 1 — external clinical metrics (B2, 10 seeds × 2 ports)

| Method | vis duct | vis artery | median 2-D sep (px) | median 3-D sep (mm) | ≥15 px pass | dual clip ≥5 mm @1.5/2.0 mm |
|---|---:|---:|---:|---:|---:|---:|
| B_fixed | 0.903 | 0.930 | 93.7 | 7.16 | 90% | 90% / 90% |
| B_serial_fair | 0.980 | 0.963 | 114.7 | 7.46 | 95% | 100% / 100% |
| C_pareto_3d | 0.937 | 0.897 | 110.5 | 7.71 | 75% | 100% / 100% |
| C_adaptive_nocbf | 0.960 | 0.943 | 118.1 | 7.58 | 90% | 100% / 100% |
| C_adaptive_cbf | 0.947 | 0.950 | 122.2 | 7.91 | 90% | 100% / 100% |

Wilcoxon Full vs baselines:
- `C_adaptive_cbf_vs_B_fixed|dsep_median_px`: p=9.5367431640625e-06
- `C_adaptive_cbf_vs_B_fixed|dsep_median_mm`: p=6.29425048828125e-05
- `C_adaptive_cbf_vs_B_fixed|clip_duct_2.0mm`: p=0.00365447998046875
- `C_adaptive_cbf_vs_B_fixed|clip_artery_2.0mm`: p=1.9073486328125e-06
- `C_adaptive_cbf_vs_B_serial_fair|dsep_median_px`: p=0.01531219482421875
- `C_adaptive_cbf_vs_B_serial_fair|dsep_median_mm`: p=0.01531219482421875
- `C_adaptive_cbf_vs_B_serial_fair|clip_duct_2.0mm`: p=0.2942523956298828
- `C_adaptive_cbf_vs_B_serial_fair|clip_artery_2.0mm`: p=0.0031528472900390625
- `C_adaptive_cbf_vs_C_pareto_3d|dsep_median_px`: p=0.013616561889648438
- `C_adaptive_cbf_vs_C_pareto_3d|dsep_median_mm`: p=0.21616744995117188
- `C_adaptive_cbf_vs_C_pareto_3d|clip_duct_2.0mm`: p=0.5216732025146484
- `C_adaptive_cbf_vs_C_pareto_3d|clip_artery_2.0mm`: p=0.36827659606933594

## Task 2 — Theorem 1 robust DT-CBF (exact physical limits, 10 seeds)

### B1|L_low

| Variant | V | F_peak (N) | eps_max | hard% | ms/step |
|---|---:|---:|---:|---:|---:|
| Nominal | 0.731 | 0.119 | 0.170 | 100% | 30.8 |
| Robust_beta0.5 | 0.719 | 0.119 | 0.169 | 100% | 31.1 |
| Robust_beta1.0 | 0.719 | 0.119 | 0.169 | 100% | 31.1 |
| Robust_beta1.5 | 0.719 | 0.119 | 0.169 | 100% | 31.0 |
| FullP_Robust_beta1.0 | 0.719 | 0.119 | 0.169 | 100% | 31.0 |

### B2|L_low

| Variant | V | F_peak (N) | eps_max | hard% | ms/step |
|---|---:|---:|---:|---:|---:|
| Nominal | 0.662 | 0.947 | 0.434 | 100% | 43.0 |
| Robust_beta0.5 | 0.677 | 0.963 | 0.436 | 100% | 41.2 |
| Robust_beta1.0 | 0.680 | 0.974 | 0.435 | 100% | 41.4 |
| Robust_beta1.5 | 0.673 | 0.959 | 0.432 | 100% | 42.2 |
| FullP_Robust_beta1.0 | 0.646 | 0.924 | 0.425 | 100% | 42.8 |

### B2|U_mid

| Variant | V | F_peak (N) | eps_max | hard% | ms/step |
|---|---:|---:|---:|---:|---:|
| Nominal | 0.900 | 1.207 | 0.499 | 90% | 54.1 |
| Robust_beta0.5 | 0.822 | 1.151 | 0.491 | 100% | 53.4 |
| Robust_beta1.0 | 0.812 | 1.119 | 0.485 | 100% | 53.7 |
| Robust_beta1.5 | 0.795 | 1.085 | 0.478 | 100% | 53.9 |
| FullP_Robust_beta1.0 | 0.760 | 1.062 | 0.473 | 100% | 51.3 |

## Task 3 — real dual-arm kinematics / RCM / collision

| Metric | Result |
|---|---:|
| Registration T_world_sofa translation | `[-0.913, -0.84, 0.3685]` m |
| Trajectories / IK frames | 20 / 341 |
| KUKA tip error mean / max | 0.967 / 6.833 mm |
| KUKA RCM error mean / max | 0.967 / 6.833 mm |
| UR tip error mean / max | 14.320 / 136.877 mm |
| UR instrument RCM mean / max | 14.017 / 99.100 mm |
| IK pass KUKA / UR | 1/20 / 0/20 |
| Min joint margin | 2.87 deg |
| Max joint velocity ratio | 10.042 |
| Min manipulability KUKA / UR | 0.4587 / 0.0000 |
| Min extracorporeal clearance | 51.980 mm |

![Fig: dual-arm](../figures/fig_v7_dual_arm_kinematics.png)

- **Honest result:** the single rigid registration cannot simultaneously map SOFA port-tip 143–155 mm to the real 100 mm tip–RCM offset; the reported RCM IK pass rates are therefore low and listed as a negative boundary result, not hidden.

## Task 4 — gallery

`sofa_sim/figures/fig_v7_b2_gallery.png` regenerated with `Ours (Full)` capped renders for L_low/U_mid and a capped close-up; Times New Roman/serif, PNG+PDF. Visual check: six panels, flat caps visible on yellow/red tubes, no white gaps/hollow mouths.

## Red-line self check

`git status` entries touching protected paths (empty means no tracked modification; TRO/bundle are pre-existing untracked trees):

```text
 M sofa_sim/controller_adaptive_cbf.py
 M sofa_sim/figures/fig_v7_b2_gallery.png
 M sofa_sim/figures/fig_v7_cbf_safety_margin.png
 M sofa_sim/figures/fig_v7_realtime_pareto.png
 M sofa_sim/make_v7_extra_figures.py
 M sofa_sim/results/v7_figure_manifest.json
 M sofa_sim/v7_adaptive.py
?? TRO/
?? sofa_sim/analyze_dual_arm.py
?? sofa_sim/eval_clinical_metrics.py
?? sofa_sim/exp_v7_robust_cbf_sweep.py
?? sofa_sim/figures/fig_v7_b2_gallery.pdf
?? sofa_sim/figures/fig_v7_clinical_metrics.pdf
?? sofa_sim/figures/fig_v7_clinical_metrics.png
?? sofa_sim/figures/fig_v7_dual_arm_kinematics.pdf
?? sofa_sim/figures/fig_v7_dual_arm_kinematics.png
?? sofa_sim/figures/fig_v7_thm1_convergence.pdf
?? sofa_sim/figures/fig_v7_thm1_convergence.png
?? sofa_sim/make_overnight_summary.py
?? sofa_sim/make_v7_clinical_figure.py
?? sofa_sim/make_v7_ours_renders.py
?? sofa_sim/make_v7_thm1_figure.py
?? sofa_sim/results/OVERNIGHT_SUMMARY.md
?? sofa_sim/results/dual_arm_kinematics_check.json
?? sofa_sim/results/dual_arm_kinematics_summary.md
?? sofa_sim/results/renders/gb_L_low_ours_v7.png
?? sofa_sim/results/renders/gb_U_mid_ours_v7.png
?? sofa_sim/results/v7_clinical_metrics.json
?? sofa_sim/results/v7_clinical_metrics_table.md
?? sofa_sim/results/v7_robust_cbf_sweep.json
?? sofa_sim/results/v7_robust_cbf_table.md
?? sofa_sim/verify_dual_arm_kinematics.py
?? touchx_sim_bundle_20261205/
```

No `git commit`/`git push` was executed. Protected v6.2 tracked files show no diff. `find TRO touchx_sim_bundle_20261205 -type f -newermt 2026-12-05 02:15` returns no files, confirming no writes to the protected trees during this run.
