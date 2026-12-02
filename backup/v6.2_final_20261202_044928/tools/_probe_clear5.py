import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, rigid_scope as rs
s62.set_kappa(1.0); f=tis.model()
for name,gxy in [('G',(72,0)),('Gmid',(58,0)),('Gfar',(40,0)),('Gy',(72,20))]:
  g=f.node_at(*gxy)
  st0=f.solve_pull(g,0,16)
  print(name,'rest F %.3f'%st0.F_r)
