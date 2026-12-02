import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, rigid_scope as rs
s62.set_kappa(1.0); f=tis.model()
tri0=f.P0[f.tris]
print('rest: rod-triangle raw', rs.segment_triangle_distance(s62.P_R,f.P0[f.node_at(72,0)],tri0), 'radius', s62.ROD_R)
def min_clear(g,psi,rho,lat,yaw,trim):
    st=s62.tissue_state(g,psi,rho,lat,yaw)
    G=st.P[g]; u=(G-s62.P_R)/np.linalg.norm(G-s62.P_R); B=G-trim*u
    return rs.segment_triangle_distance(s62.P_R,B,st.P[f.tris])-s62.ROD_R
for trim in (2,5,8,12):
  vals=[min_clear(f.node_at(72,0),psi,16,0,0,trim) for psi in (0,20,35,55,75,100)]
  print('trim',trim,' '.join('%5.1f'%v for v in vals))
