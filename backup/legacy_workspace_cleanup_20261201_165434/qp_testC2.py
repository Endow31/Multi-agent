import importlib.util
spec=importlib.util.spec_from_file_location('e','sim/exp_v5_closed_loop.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
r=e.run('C',nsteps=12,dx_end=-36.0)
print('succ',r['succ'],'meanV',r['meanV'],'Lend',r['Lend'],'timing',r['timing'],r['qp_iters'])
for row in r['rows']: print(row['k'],round(row['dx'],1),'V',None if row['V'] is None else round(row['V'],3),'hard',row['hard'],'L',round(row['L'],1),'roll',round(row['roll'],1),'beta',round(row['x'][0],1))
