import importlib.util, numpy as np, json
spec=importlib.util.spec_from_file_location("fs","sim/feasibility_sim.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
out=[]
for L in (0,8,16,24,32,40,42):
    P=m.solve_retraction(m.G0+L*np.array([-np.cos(np.deg2rad(70)),0,np.sin(np.deg2rad(70))]))
    out.append(dict(lift=L,grasp_z=float(P[m.GRASP,2]),max_z=float(P[:,2].max())))
    print(L, round(P[m.GRASP,2],2))
json.dump(out,open("sim/results/e17_grasp_height.json","w"),indent=1)
