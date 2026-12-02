import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
P=s5.mesh(28); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
C=np.array([12.7,-13.4,19.8]); port=np.array([131.8,-16.2,66.8])
for d,r in [(0,177.5),(30,35),(70,35)]:
    sc=s5.RigidScope(port,d); ax=sc.axis(C,r)
    g=m.target_geometry(pos,nrm,C,ax)
    print(d,'axis',np.round(ax,3),'dir mean',np.round(g['dirs'].mean(0),3),'fov',g['fov'].mean(),'dist',g['dist'].mean(),'res',g['res'].mean(),'theta',g['theta'].mean())
    print('   C->t',np.round(t-C,1),'norm',np.linalg.norm(t-C))
