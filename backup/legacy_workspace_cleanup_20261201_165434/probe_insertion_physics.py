import sys,numpy as np
sys.path.insert(0,'sim'); import scene_v5 as s5, metrics_v5 as m
L=28;P=s5.mesh(L);pos,nrm,t,n=s5.target_patch(0,0,P,lam=1.0)
port=np.array(s5.PORTS['U_mid'][0]);u=s5.access_dir('U_mid')
print('port',port,'u',u,'t',t,'n',n)
for s in [80,120,160,200,240]:
 C=port+s*u
 r=s5.best_roll(u,30,C,t); ax=s5.roll_axis(u,30,r)
 e=m.evaluate(P,C,port,30,r,pos,nrm,kappa=1.0)
 print('s',s,'C',np.round(C,1),'roll',round(r,1),'theta',round(e['theta'],2),'alpha',round(e['alpha'],2),'depth',round(e['depth'],1),'V',round(e['V'],3),'inc',round(e['inc_ok_frac'],2))
