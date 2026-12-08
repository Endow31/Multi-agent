# Theorem 1 robust DT-CBF sensitivity (exact physical limits)

## B1|L_low

| Variant | V | cover | F_peak (N) | eps_max | hard% | steps | ms/step |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nominal | 0.731 | 1.000 | 0.119 | 0.170 | 100% | 12.6 | 30.8 |
| Robust_beta0.5 | 0.719 | 1.000 | 0.119 | 0.169 | 100% | 11.7 | 31.1 |
| Robust_beta1.0 | 0.719 | 1.000 | 0.119 | 0.169 | 100% | 11.7 | 31.1 |
| Robust_beta1.5 | 0.719 | 1.000 | 0.119 | 0.169 | 100% | 11.7 | 31.0 |
| FullP_Robust_beta1.0 | 0.719 | 1.000 | 0.119 | 0.169 | 100% | 11.7 | 31.0 |

## B2|L_low

| Variant | V | cover | F_peak (N) | eps_max | hard% | steps | ms/step |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nominal | 0.662 | 1.000 | 0.947 | 0.434 | 100% | 12.7 | 43.0 |
| Robust_beta0.5 | 0.677 | 1.000 | 0.963 | 0.436 | 100% | 13.5 | 41.2 |
| Robust_beta1.0 | 0.680 | 1.000 | 0.974 | 0.435 | 100% | 13.8 | 41.4 |
| Robust_beta1.5 | 0.673 | 1.000 | 0.959 | 0.432 | 100% | 13.5 | 42.2 |
| FullP_Robust_beta1.0 | 0.646 | 0.960 | 0.924 | 0.425 | 100% | 16.4 | 42.8 |

## B2|U_mid

| Variant | V | cover | F_peak (N) | eps_max | hard% | steps | ms/step |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nominal | 0.900 | 0.960 | 1.207 | 0.499 | 90% | 15.8 | 54.1 |
| Robust_beta0.5 | 0.822 | 0.873 | 1.151 | 0.491 | 100% | 18.7 | 53.4 |
| Robust_beta1.0 | 0.812 | 0.860 | 1.119 | 0.485 | 100% | 18.7 | 53.7 |
| Robust_beta1.5 | 0.795 | 0.840 | 1.085 | 0.478 | 100% | 18.7 | 53.9 |
| FullP_Robust_beta1.0 | 0.760 | 0.800 | 1.062 | 0.473 | 100% | 21.6 | 51.3 |

## Wilcoxon vs Nominal
- B1|L_low|Robust_beta0.5_vs_Nominal: p(V)=0.375, p(Fp)=1.0, p(eps)=0.25
- B1|L_low|Robust_beta1.0_vs_Nominal: p(V)=0.375, p(Fp)=1.0, p(eps)=0.25
- B1|L_low|Robust_beta1.5_vs_Nominal: p(V)=0.375, p(Fp)=1.0, p(eps)=0.25
- B1|L_low|FullP_Robust_beta1.0_vs_Nominal: p(V)=0.375, p(Fp)=1.0, p(eps)=0.25
- B2|L_low|Robust_beta0.5_vs_Nominal: p(V)=0.5, p(Fp)=0.25, p(eps)=0.75
- B2|L_low|Robust_beta1.0_vs_Nominal: p(V)=0.625, p(Fp)=0.4375, p(eps)=1.0
- B2|L_low|Robust_beta1.5_vs_Nominal: p(V)=0.84375, p(Fp)=0.5625, p(eps)=0.84375
- B2|L_low|FullP_Robust_beta1.0_vs_Nominal: p(V)=0.15625, p(Fp)=0.15625, p(eps)=0.3125
- B2|U_mid|Robust_beta0.5_vs_Nominal: p(V)=0.109375, p(Fp)=0.1875, p(eps)=0.125
- B2|U_mid|Robust_beta1.0_vs_Nominal: p(V)=0.109375, p(Fp)=0.125, p(eps)=0.125
- B2|U_mid|Robust_beta1.5_vs_Nominal: p(V)=0.109375, p(Fp)=0.09375, p(eps)=0.078125
- B2|U_mid|FullP_Robust_beta1.0_vs_Nominal: p(V)=0.0546875, p(Fp)=0.09375, p(eps)=0.046875
