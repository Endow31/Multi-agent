import numpy as np
P=np.array([120.,0,65]); T=np.array([38.,0,-.6]); d=np.deg2rad(30)
v=T-P; L=np.linalg.norm(v); u=v/L
n=np.array([-v[2],0,v[0]]); n/=np.linalg.norm(n)
R=L/(2*np.sin(d)); h=np.sqrt(R*R-(L/2)**2); M=(P+T)/2
for sgn in (1,-1):
    Cc=M+sgn*h*n
    print('sgn',sgn,'R',R,'h',h,'center',Cc)
    for th in np.linspace(0,2*np.pi,12):
        C=Cc+R*(np.cos(th)*u+np.sin(th)*n)
        a=P-C; b=T-C
        ang=np.degrees(np.arccos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1,1)))
        print('  th%.0f C%s ang%.1f sl%.1f dep%.1f'%(np.degrees(th),np.round(C,1),ang,np.linalg.norm(C-P),np.linalg.norm(C-T)))
