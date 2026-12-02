import sys, json, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, rigid_scope as rs
s62.set_kappa(1.0); f=tis.model()
def rod_clear(g,psi,rho,lat,yaw,trim=10.0):
    st=s62.tissue_state(g,psi,rho,lat,yaw)
    G=st.P[int(g)]; u=(G-s62.P_R); L=np.linalg.norm(u); u=u/L
    A=s62.P_R; B=G-trim*u
    tri=st.P[f.tris]
    return rs.segment_triangle_distance(A,B,tri)-s62.ROD_R
for psi in (0,10,20,35,55,75,100,120):
    print('psi',psi,'rod_clear',round(rod_clear(f.node_at(72,0),psi,16,0,0),2))
