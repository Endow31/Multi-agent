import numpy as np
z=np.load('sim/results/_mesh_L_cache.npz'); L=z['L']; P=z['P']
for l in [0,24,44]:
 Q=P[np.argmin(abs(L-l))].reshape(17,15,3)
 print('L',l,'corner high x center',Q[-1,7],'max z',Q.reshape(-1,3)[np.argmax(Q[:,:,2])])
