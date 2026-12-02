import sys,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5
for L in range(16,45,2):
 P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=1); sep,clr=s5.separation_mask(P,pos,4)
 print(L,round(sep.mean(),2),round(clr.min(),2))
