import sys,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5,metrics_v5 as m
port=np.array(s5.PORTS['U_left'][0]);u0=s5.access_dir('U_left');P=s5.mesh(20);pos,nrm,tgt,n=s5.target_patch(0,0,P,lam=0)
pol=2.0;az=260.0;a=np.array([0.,0.,1.]);e1=s5.unit(np.cross(u0,a));e2=np.cross(u0,e1)
u=s5.unit(np.cos(np.deg2rad(pol))*u0+np.sin(np.deg2rad(pol))*(np.cos(np.deg2rad(az))*e1+np.sin(np.deg2rad(az))*e2))
for s in [80,90,100,110,120]:
 C=port+s*u
 r=s5.best_roll(u,0,C,tgt)
 print('s',s,'r',r,'upright',s5.upright_roll(u,0))
 e=m.evaluate(P,C,port,0,r,pos,nrm)
 print('  C',np.round(C,1),'V',round(e['V'],3),'hard',e['usable_hard'],'th',round(e['theta'],1),'depth',round(e['depth'],1),'cl',round(m.clearance_along_shaft(P,C,port),2))
