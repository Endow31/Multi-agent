import json,numpy as np
from pathlib import Path
d=json.loads(Path('figures/fig17_v5_scene_definition.png.figdata.json').read_text(encoding='utf-8'))
P=np.array(d['port_xyz']); C=np.array(d['tip']); t=np.array(d['target']); n=np.array(d['normal']); ax=np.array(d['axis'])
def u(x): return x/np.linalg.norm(x)
def ang(a,b): return np.degrees(np.arccos(np.clip(u(a)@u(b),-1,1)))
print('shaft vs (t-C)',ang(C-P,t-C),'shaft vs axis',ang(C-P,ax),'axis vs (t-C)',ang(ax,t-C))
print('theta (C->t vs n)',ang(t-C,n),'theta (t->C vs n)',ang(C-t,n))
print('alpha stored',d['alpha'])
print('axis',u(ax),'shaft',u(C-P))