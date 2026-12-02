import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
P=s5.mesh(32); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
print('ROI',np.round(t,1))
for px,py,pz,b,az in [(125,0,50,28,180),(125,25,50,28,180),(125,-25,50,28,180),(120,35,55,28,180),(120,-35,55,28,180),(140,25,45,25,180),(140,-25,45,25,180)]:
    u=s5.access_dir('U_mid',b,az); port=np.array([px,py,pz])
    # find tip on ray closest to ROI
    s=(t-port)@u; C=port+s*u
    if s<30: print(port,'s',round(s,1),'too short'); continue
    print('\nport',port,'u',np.round(u,2),'s',round(s,1),'C',np.round(C,1),'z',round(C[2],1))
    for d in (0,30,70):
        best=None
        for r in s5.roll_for_downward(u,d,target=None):
            e=m.evaluate(P,C,port,d,r,pos,nrm)
            key=(e['V'],e['ctr'])
            if best is None or key>best[0]: best=(key,r,e)
        if best:
            _,r,e=best
            print('  d%2d r%5.0f V%.2f vis%.2f fov%.2f th%.1f dep%.1f axis%s'%(d,r,e['V'],e['visible'],e['fov'],e['theta'] or -1,e['depth'],np.round(e['axis'],2)))
