import numpy as np
for beta in (20,28,35):
  b=np.deg2rad(beta)
  for h in (18,22,25):
    print(beta,h,'horiz needed for theta<=65:',round(h/np.tan(np.deg2rad(65)),1),'max theta at tip depth 60:',round(90-beta,1))
