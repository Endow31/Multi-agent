import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, rigid_scope as rs
s62.set_kappa(1.0); f=tis.model()
def min_clear(psi,rho,lat,yaw,g=None,trim=8.0):
    g=f.node_at(72,0) if g is None else g
    st=s62.tissue_state(g,psi,rho,lat,yaw)
    G=st.P[g]; u=(G-s62.P_R)/np.linalg.norm(G-s62.P_R); B=G-trim*u
    tri=st.P[f.tris]
    return rs.segment_triangle_distance(s62.P_R,B,tri)-s62.ROD_R
for lat in (-14,-7,0,7,14):
  row=[]
  for psi in (0,20,35,55,75,100,120):
    row.append(min_clear(psi,16,lat,0))
  print('lat %3d'%lat, ' '.join('%6.2f'%v for v in row))
