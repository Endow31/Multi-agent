import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
T=np.array([38.,0.,-0.6])
def tips_for_angle(P,T,delta_deg):
    P=np.asarray(P,float); v=T-P; L=np.linalg.norm(v); u=v/L
    d=np.deg2rad(delta_deg)
    out=[]
    # sample the cone around shaft direction: any C whose axis makes delta with C->P
    for sl in np.linspace(30,200,171):
        C=P+sl*u
        a=C-T; a/=np.linalg.norm(a)
        ang=np.degrees(np.arccos(np.clip(a@u,-1,1)))
        if abs(ang-delta_deg)<3:
            out.append((C,sl,ang))
    return out
for P in [(110,0,55),(120,0,65),(130,0,70)]:
    r=tips_for_angle(P,T,30)
    print(P, [(round(x[1],0),round(x[2],1)) for x in r][:10])
