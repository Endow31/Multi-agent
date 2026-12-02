import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
import metrics_v5 as m
P = s5.mesh(28.0)
pos, nrm, t, n = s5.target_patch(0,0,P,lam=1.0)
print("target", np.round(t,2), "n", np.round(n,3))
for beta, az, s in [(25,200,110),(30,190,105),(28,210,115),(32,170,110),(24,150,100),(30,240,100),(35,180,120)]:
    b=np.deg2rad(beta); a=np.deg2rad(az)
    u=np.array([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),-np.sin(b)])
    port=t-s*u
    C=port+s*u
    print("\nb=%d az=%d s=%d port=%s C=%s z=%.1f"%(beta,az,s,np.round(port,1),np.round(C,1),C[2]))
    for d in (0,30,70):
        rolls=[]
        for r in np.arange(-180,180,2.5):
            nax=s5.roll_axis(s5.unit(C-port),d,r)
            if nax[2] < -0.05: rolls.append((nax@s5.unit(t-C),r,nax))
        if not rolls:
            print("  d=%2d down none"%d); continue
        rolls.sort(reverse=True)
        for sc,r,nax in rolls[:2]:
            e=m.evaluate(P,C,port,d,r,pos,nrm)
            print("  d=%2d r=%6.1f score=%.3f axis=%s V=%.2f vis=%.2f fov=%.2f th=%.1f depth=%.1f roll=%.1f "%(d,r,sc,np.round(nax,2),e['V'],e['visible'],e['fov'],e['theta'] or -1,e['depth'],e['roll']))
