import sys, numpy as np
sys.path.insert(0,'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, controller_v62 as ctrl, protocol_v62 as P
s62.set_kappa(1.0); s62.DELTA=30.0
f=tis.model()
for pname in ('U_mid','U_left','U_right','L_low'):
    P.set_lesion([0,0]); port=P.trial_port(pname); g=f.node_at(72,0)
    xs,es=ctrl.initial_scope(port,g)
    print('PORT',pname,'init psi %.1f'%xs[0], 'sight %.2f scope %.2f'%(s62.sight_rod_clearance(es['tip'],es['target'],g,xs[0],xs[1],xs[2],xs[3]), s62.clearance_along_shaft(es['tip'],port,g,xs[0],xs[1],xs[2],xs[3])))
    for psi in (0,10,20,35,55,75,100):
        x=xs.copy(); x[0]=psi; e=ctrl.evaluate(port,g,x)
        st=s62.tissue_state(g,psi,16,0,0); G=st.P[g]; u=(G-s62.P_R)/np.linalg.norm(G-s62.P_R); B=G-8*u
        import rigid_scope as rs
        rod=rs.segment_triangle_distance(s62.P_R,B,st.P[f.tris])-s62.ROD_R
        print('  psi %5.1f sight %6.2f scope %6.2f rod %5.2f V %.3f cover %.3f'%(psi,s62.sight_rod_clearance(e['tip'],e['target'],g,psi,16,0,0),s62.clearance_along_shaft(e['tip'],port,g,psi,16,0,0),rod,e['V'],e['cover']))
