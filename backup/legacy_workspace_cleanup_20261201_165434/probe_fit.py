import numpy as np
P=np.array([135.,0,51]); T=np.array([38.,0,-.6]); delta=30
v=T-P; L=np.linalg.norm(v); u=v/L
d=np.deg2rad(delta)
R=L/(2*np.sin(d)); h=np.sqrt(R*R-(L/2)**2); M=(P+T)/2
n=np.array([0,1,0])
for sgn in (1,-1):
    Cc=M+sgn*h*n
    for th in np.linspace(0,2*np.pi,8,endpoint=False):
        e1=u; e2=np.cross(n,u)
        C=Cc+R*(np.cos(th)*e1+np.sin(th)*e2)
        a=(P-C)/np.linalg.norm(P-C); b=(T-C)/np.linalg.norm(T-C)
        ang=np.degrees(np.arccos(np.clip(a@b,-1,1)))
        sh=(C-P)/np.linalg.norm(C-P)
        beta=np.degrees(np.arcsin(-sh[2]))
        print('sgn%d th%.0f C%s angle%.1f beta%.1f sl%.0f dep%.0f'%(sgn,np.degrees(th),np.round(C,1),ang,beta,np.linalg.norm(C-P),np.linalg.norm(C-T)))
