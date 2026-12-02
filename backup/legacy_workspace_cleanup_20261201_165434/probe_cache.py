import numpy as np
z=np.load(r'sim/results/_mesh_L_cache.npz')
print(z.files)
for k in z.files:
    a=z[k]
    print(k,a.shape,a.dtype, a.ravel()[:5])
