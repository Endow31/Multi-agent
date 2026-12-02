import numpy as np
src=open('sim/proto_drape.py',encoding='utf-8-sig').read().split("print('lift | strain")[0]; exec(src)
for L in [0,10,20]:
    P=solve(G0+np.array([-0.25*L,0,L])); tp=P[TR]
    print('\nLIFT',L)
    for el in [-20,-10,0,5,15,30,50,70]:
        best=0
        for az in [0,45,90,135,180,225,270,315]:
            for r in [40,55,70,85,100]:
                a=np.deg2rad(el); b=np.deg2rad(az)
                C=ROI_C+r*np.array([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)])
                dirs=ROI-C; dist=np.linalg.norm(dirs,axis=1); dirs/=dist[:,None]
                axis=(ROI_C-C)/np.linalg.norm(ROI_C-C)
                fov=(dirs@axis)>np.cos(np.deg2rad(37.5))
                best=max(best,float((fov&~ray(C,dirs,tp)).mean()))
        print(f'  el{el:+03d} bestVis {best:.2f}')
