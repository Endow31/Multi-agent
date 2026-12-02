import importlib.util,numpy as np
spec=importlib.util.spec_from_file_location('e','sim/exp_v5_closed_loop.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
for mode in ['C','C-local']:
 r=e.run(mode,nsteps=10,dx_end=-24.0)
 print(mode,'succ',round(r['succ'],3),'meanV',round(r['meanV'],3),'Lend',round(r['Lend'],1),'qp_iters',r['qp_iters'])
