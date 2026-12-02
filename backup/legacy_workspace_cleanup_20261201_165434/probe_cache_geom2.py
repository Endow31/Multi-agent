import numpy as np
z=np.load(r'sim/results/_mesh_L_cache.npz'); L=z['L']; P=z['P']
for k in (0,6,12,18,22):
  Q=P[k].reshape(17,15,3)
  print('L',L[k],'x range',round(Q[...,0].min(),1),round(Q[...,0].max(),1),'y range',round(Q[...,1].min(),1),round(Q[...,1].max(),1),'z range',round(Q[...,2].min(),1),round(Q[...,2].max(),1))
  print('  row j=7 x',np.round(Q[:,7,0],1))
