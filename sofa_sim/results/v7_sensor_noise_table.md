# Sensor noise / delay stress test

| Port | Noise | Method | true hard% | V | F_peak (N) | eps_max |
|---|---|---|---:|---:|---:|---:|
| L_low | Clean | Nominal DT-CBF | 100% | 0.662 | 0.947 | 0.434 |
| L_low | Clean | Robust DT-CBF β=1.0 | 100% | 0.680 | 0.974 | 0.435 |
| L_low | Clean | Robust DT-CBF β=1.5 | 100% | 0.673 | 0.959 | 0.432 |
| L_low | Mild (Hardware-Nominal) | Nominal DT-CBF | 100% | 0.668 | 0.922 | 0.426 |
| L_low | Mild (Hardware-Nominal) | Robust DT-CBF β=1.0 | 100% | 0.666 | 0.917 | 0.419 |
| L_low | Mild (Hardware-Nominal) | Robust DT-CBF β=1.5 | 100% | 0.660 | 0.906 | 0.416 |
| L_low | Moderate (2x + 1-step delay) | Nominal DT-CBF | 50% | 0.655 | 1.496 | 0.541 |
| L_low | Moderate (2x + 1-step delay) | Robust DT-CBF β=1.0 | 90% | 0.680 | 1.274 | 0.488 |
| L_low | Moderate (2x + 1-step delay) | Robust DT-CBF β=1.5 | 90% | 0.672 | 1.262 | 0.485 |
| L_low | Severe (3x + delay + 10% outlier) | Nominal DT-CBF | 70% | 0.616 | 1.343 | 0.508 |
| L_low | Severe (3x + delay + 10% outlier) | Robust DT-CBF β=1.0 | 80% | 0.610 | 1.193 | 0.475 |
| L_low | Severe (3x + delay + 10% outlier) | Robust DT-CBF β=1.5 | 90% | 0.606 | 1.164 | 0.469 |
| U_mid | Clean | Nominal DT-CBF | 90% | 0.900 | 1.207 | 0.499 |
| U_mid | Clean | Robust DT-CBF β=1.0 | 100% | 0.812 | 1.119 | 0.485 |
| U_mid | Clean | Robust DT-CBF β=1.5 | 100% | 0.795 | 1.085 | 0.478 |
| U_mid | Mild (Hardware-Nominal) | Nominal DT-CBF | 90% | 0.889 | 1.221 | 0.503 |
| U_mid | Mild (Hardware-Nominal) | Robust DT-CBF β=1.0 | 100% | 0.754 | 1.091 | 0.479 |
| U_mid | Mild (Hardware-Nominal) | Robust DT-CBF β=1.5 | 100% | 0.754 | 1.072 | 0.475 |
| U_mid | Moderate (2x + 1-step delay) | Nominal DT-CBF | 90% | 0.891 | 1.232 | 0.508 |
| U_mid | Moderate (2x + 1-step delay) | Robust DT-CBF β=1.0 | 100% | 0.791 | 1.082 | 0.484 |
| U_mid | Moderate (2x + 1-step delay) | Robust DT-CBF β=1.5 | 100% | 0.793 | 1.089 | 0.484 |
| U_mid | Severe (3x + delay + 10% outlier) | Nominal DT-CBF | 90% | 0.884 | 1.206 | 0.511 |
| U_mid | Severe (3x + delay + 10% outlier) | Robust DT-CBF β=1.0 | 100% | 0.771 | 1.096 | 0.485 |
| U_mid | Severe (3x + delay + 10% outlier) | Robust DT-CBF β=1.5 | 100% | 0.776 | 1.099 | 0.486 |
