# Long-horizon robustness — final measured summary

## Task A — 240 trials (complete)

| Port | Noise | Nominal true hard% | Robust β=1.0 | Robust β=1.5 |
|---|---|---:|---:|---:|
| L_low | Clean / Mild | 100 / 100 | 100 / 100 | 100 / 100 |
| L_low | Moderate / Severe | 50 / 70 | 90 / 80 | 90 / 90 |
| U_mid | Clean / Mild | 90 / 90 | 100 / 100 | 100 / 100 |
| U_mid | Moderate / Severe | 90 / 90 | 100 / 100 | 100 / 100 |

Hard safety, peak force and strain were evaluated on the **true noiseless SOFA state**; only controller observations were perturbed. Data: `results/v7_sensor_noise_stress.json`, table `v7_sensor_noise_table.md`.

## Task B — 960 cross-subject + 60 shock (complete)

Mid-trial fascia stiffness ×3 at k=5, true hard%:

| Port | Nominal | Robust β=1.0 | Robust β=1.5 |
|---|---:|---:|---:|
| L_low | 70% | **100%** | **100%** |
| U_mid | 40% | **100%** | **100%** |

Cross E×κ results: 96 groups in `v7_mechanics_generalization_table.md`. **Limitation:** the RLS innovation channel stayed 0 after the shock because the update is skipped when |Δp|<0.15 mm; the figure panel (c) is explicitly annotated as a diagnostic limitation, not a spike. Data: `results/v7_mechanics_generalization.json`.

## Task C — front-end calibration + RGB closed loop (complete, negative closed-loop result)

Front-end on 150 RGB frames with brightness/glare/noise: e_x/e_y **MAE=0.044, RMSE=0.062, Pearson r=0.918**, **3.94 ms/frame, 100% <5 ms**.

RGB closed loop (5 seeds/port, visual O replaces geometric O):
- L_low: hard **3/5**, mean V **0.269**, max F **1.528 N** (one violation).
- U_mid: hard **5/5**, mean V **0.526**, max F 1.454 N.
- Geometric 5-seed reference: 5/5 both ports, V 0.668 / 0.776.

**Honest conclusion:** front-end calibration passes, but the visual closed loop is not yet deployable; L_low has force violations and visibility degradation. Data: `results/v7_vision_closed_loop.json`, `v7_vision_frontend_check.json`, figures `fig_v7_vision_frontend.{png,pdf}`.

## Task D — Synchronized 3-D dual-arm + 30° scope videos (`L_low` & `U_mid`, rewritten & verified)

- `videos/v7_dual_arm_3d_sync_L_low.mp4`: 1920×744, 199 frames (161 unique interpolated states), 20 fps, 9.95 s, H.264 Constrained Baseline / `yuv420p` / `faststart` (`L_low` seed 1, `V: 0.00 -> 0.70`, `F_r = 1.33/1.50 N`, min instrument clearance `12.4 mm`).
- `videos/v7_dual_arm_3d_sync_U_mid.mp4`: 1920×744, 183 frames (145 unique interpolated states), 20 fps, 9.15 s, H.264 Constrained Baseline / `yuv420p` / `faststart` (`U_mid` seed 2, `V: 0.00 -> 0.96`, `F_r = 1.01/1.50 N`, min instrument clearance `21.1 mm`).
- Verified visually (start/mid/end frames): 4-way synchronization across full dual-arm STL setup, surgical workspace close-up with true sliding-RCM trocars, live 30° endoscopic view (showing lifted gallbladder, yellow cystic duct, red cystic artery, and forceps), and unobstructed Times New Roman header/footer telemetry HUD.

## Visual checks

- Task A/B/C figures: Times New Roman/serif + STIX, 300 DPI PNG + vector PDF; inspected, no text overlap/truncation.
- Task D frames: inspected as above.

## Red line

- `find TRO touchx_sim_bundle_20261205 -type f -newermt '2026-12-05 21:46'`: no output (no writes).
- v6.2 protected paths `git diff`: empty.
- No `git commit` / `git push`.
