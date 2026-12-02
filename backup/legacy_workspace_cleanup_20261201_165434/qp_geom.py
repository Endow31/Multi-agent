import sys,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5,metrics_v5 as m
port=np.array(s5.PORTS['U_mid'][0]); P=s5.mesh(24); pos,nrm,t,n=s5.target_patch(0,0,P,lam=1)
print('t',t,'n',n)
for beta in [22,26,30,34]:
 for s in [100,140,180,220]:
  u=np.array([np.cos(np.deg2rad(beta))*np.cos(np.pi),np.cos(np.deg2rad(beta))*0,-np.sin(np.deg2rad(beta))])
  C=port+s*u
  if C[2]<0 or C[2]>85: continue
  for roll in [0]:
   ax=s5.roll_axis(s5.unit(C-port),30,roll)
   e=m.evaluate(P,C,port,30,roll,pos,nrm)
   print('beta',beta,'s',s,'Cz',round(C[2],1),'axz',round(ax[2],2),'V %.2f th %.1f cov %.2f ctr %.2f depth %.0f cl %.1f'%(e['V'],e['theta'] or -1,e['cover'],e['ctr'],e['depth'],m.clearance_along_shaft(P,C,port)))
