import sys, numpy as np
sys.path.insert(0,'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, controller_v62 as ctrl
s62.set_kappa(1.0); s62.DELTA=30.0
port = s62.PORTS['U_mid'][0]; g = tis.model().node_at(72.0,0.0)
x0,e0=ctrl.initial_scope(port,g)
vals=[]; best=[]
for psi in np.arange(0,141,5.0):
  x=x0.copy(); x[0]=psi
  e=ctrl.evaluate(port,g,x)
  vals.append((psi,e['roll'],e['tilt'],e['disp'],e['cover'],e['V'],e['theta']))
for v in vals: print('psi %5.1f roll %6.2f tilt %6.1f drag %5.1f cover %.3f V %.3f theta %s'%(v[0],v[1],v[2],v[3],v[4],v[5],('%.1f'%v[6]) if v[6] is not None else 'NA'))
