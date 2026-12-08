# External clinical metrics (B2, kappa=1, 30 deg)

| Method | Vis duct | Vis artery | min sep px | median sep px | median sep mm | 15 px pass | dual clip 1.5 mm | dual clip 2.0 mm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B_fixed | 0.903 | 0.930 | 43.7 | 93.7 | 7.16 | 90% | 90% | 90% |
| B_serial_fair | 0.980 | 0.963 | 50.6 | 114.7 | 7.46 | 95% | 100% | 100% |
| C_pareto_3d | 0.937 | 0.897 | 42.9 | 110.5 | 7.71 | 75% | 100% | 100% |
| C_adaptive_nocbf | 0.960 | 0.943 | 48.0 | 118.1 | 7.58 | 90% | 100% | 100% |
| C_adaptive_cbf | 0.947 | 0.950 | 51.5 | 122.2 | 7.91 | 90% | 100% | 100% |

Wilcoxon (Full vs baseline):
- C_adaptive_cbf_vs_B_fixed|dsep_median_px: p=9.5367431640625e-06
- C_adaptive_cbf_vs_B_fixed|dsep_median_mm: p=6.29425048828125e-05
- C_adaptive_cbf_vs_B_fixed|clip_duct_2.0mm: p=0.00365447998046875
- C_adaptive_cbf_vs_B_fixed|clip_artery_2.0mm: p=1.9073486328125e-06
- C_adaptive_cbf_vs_B_serial_fair|dsep_median_px: p=0.01531219482421875
- C_adaptive_cbf_vs_B_serial_fair|dsep_median_mm: p=0.01531219482421875
- C_adaptive_cbf_vs_B_serial_fair|clip_duct_2.0mm: p=0.2942523956298828
- C_adaptive_cbf_vs_B_serial_fair|clip_artery_2.0mm: p=0.0031528472900390625
- C_adaptive_cbf_vs_C_pareto_3d|dsep_median_px: p=0.013616561889648438
- C_adaptive_cbf_vs_C_pareto_3d|dsep_median_mm: p=0.21616744995117188
- C_adaptive_cbf_vs_C_pareto_3d|clip_duct_2.0mm: p=0.5216732025146484
- C_adaptive_cbf_vs_C_pareto_3d|clip_artery_2.0mm: p=0.36827659606933594
