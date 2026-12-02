import sys, os, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis
s62.set_kappa(1.0)
f = tis.model(); bed = tis.FasciaBed(f)
for g, p in [(f.node_at(72,0),[72,0]), (f.node_at(46,20),[46,20]), (f.node_at(70,-20),[70,-20]), (f.node_at(46,-20),[46,-20])]:
    print('G', p)
    for psi in (20,55,75,100,120):
        st = f.solve_pull(g, psi, 16, 0, 0)
        H = st.P[bed.host]; H0 = f.P0[bed.host]
        c = bed.P_deep.mean(0)
        r0 = H0[:,:2]-c[:2]; r = H[:,:2]-c[:2]
        a = np.sum(r0[:,0]*r[:,1]-r0[:,1]*r[:,0]); b = np.sum(r0[:,0]*r[:,0]+r0[:,1]*r[:,1])
        th = np.degrees(np.arctan2(a,b))
        print(' psi %d theta_host %.2f' % (psi, th))
