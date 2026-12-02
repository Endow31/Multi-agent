import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
T=np.array([38.,0.,-0.6])
def tips_for_angle(P,T,delta_deg):
    P=np.asarray(P,float); v=T-P; L=np.linalg.norm(v); u=v/L
    d=np.deg2rad(delta_deg); R=L/(2*np.sin(d)); h=np.sqrt(max(R*R-(L/2)**2,0))
    # perpendicular in xz plane
    n=np.array([-v[2],0,v[0]]); n/=np.linalg.norm(n)
    M=(P+T)/2
    out=[]
    for sgn in (1,-1):
        Cc=M+sgn*h*n
        # parametrize circle in plane spanned by u and n
        for th in np.linspace(0,2*np.pi,720):
            C=Cc+R*(np.cos(th)*u+np.sin(th)*n)
            a=T-C; a/=np.linalg.norm(a); sh=C-P; sl=np.linalg.norm(sh); sh/=sl
            ang=np.degrees(np.arccos(np.clip(a@sh,-1,1)))
            if abs(ang-delta_deg)<1e-3:
                beta=np.degrees(np.arcsin(sh[2]))
                out.append((C,sl,beta,np.linalg.norm(T-C),sh,a))
    return out
for P in [(110,0,55),(120,0,65),(130,0,70),(120,30,60),(120,-30,60),(100,0,45),(140,0,80),(110,20,50)]:
    res=tips_for_angle(P,T,30)
    good=[r for r in res if 5<=r[0][2]<=80 and 40<=r[1]<=180 and 15<=r[2]<=40 and r[3]>=25]
    print('\nP',P,'n',len(good))
    for C,sl,beta,dep,sh,a in good[:8]:
        print('  C%s sl%.0f beta%.1f dep%.0f axis%s'%(np.round(C,1),sl,beta,dep,np.round(a,2)))
