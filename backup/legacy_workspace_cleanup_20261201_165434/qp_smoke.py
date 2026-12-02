import sys,time,numpy as np
sys.path.insert(0,'sim')
import importlib.util
spec=importlib.util.spec_from_file_location('e','sim/exp_v5_closed_loop.py'); e=importlib.util.module_from_spec(spec); spec.loader.exec_module(e)
port=np.array(e.s5.PORTS['U_mid'][0],float); x=np.array([28.0,180.0,140.0,0.0,24.0])
for dx in [0,-12,-24,-36]:
 ev=e.evaluate_x(x,port,dx)
 print('dx',dx,'->',None if ev is None else ('V %.3f hard %s theta %.1f depth %.1f'%(ev['V'],ev['usable_hard'],ev['theta'] or -1,ev['depth'])))
tacc=dict(grad=0,qp=0,verify=0,qp_iters=0,n=0)
t=time.time(); z,f0,g=e.qp_step(x,port,-24,tacc); print('qp step dt %.3f f0 %.3f z'%(time.time()-t,f0),np.round(z,2),g)
