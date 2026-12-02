import numpy as np, sys, json
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
for L in [0,8,16,24,32,44]:
 P=s5.mesh(L)
 print('\nL',L)
 for k in [0,1]:
  pos,nrm,t,n=s5.target_patch(0,0,P,lam=k)
  sep,clr=s5.separation_mask(P,pos,4.0)
  print(' k',k,'t',np.round(t,2),'n',np.round(n,3),'sepfrac',round(sep.mean(),3),'clr',round(clr.min(),2),round(clr.max(),2))
 q=np.asarray(P).reshape(s5.NX,s5.NY,3)
 print(' z at x0 mid',round(q[0,7,2],2),'z at xmid mid',round(q[8,7,2],2),'z at xmax mid',round(q[-1,7,2],2),'x range',round(q[0,0,0],2),round(q[-1,0,0],2))
