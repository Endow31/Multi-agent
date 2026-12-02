import importlib.util,numpy as np
spec=importlib.util.spec_from_file_location('e','sim/exp_v5_closed_loop.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
port=np.array(e.s5.PORTS['U_mid'][0])
x=np.array([33.0,180.0,154.3,-180.0,24.0])
for dx in [0,-12,-24,-36]:
 ev=e.evaluate_x(x,port,dx); print(dx,None if ev is None else (round(ev['V'],3),ev['usable_hard'],round(ev['theta'],1),round(ev['depth'],1),round(ev['alpha'],1)))
