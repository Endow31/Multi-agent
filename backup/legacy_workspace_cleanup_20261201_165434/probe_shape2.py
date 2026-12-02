import numpy as np
z=np.load(r'sim/results/_mesh_L_cache.npz'); P=z['P'][-1].reshape(17,15,3)
j=7
for i in range(17): print(i,round(P[i,j,0],1),round(P[i,j,1],1),round(P[i,j,2],1))
print('y min at each x', [round(P[i,:,1].min(),1) for i in range(17)])
