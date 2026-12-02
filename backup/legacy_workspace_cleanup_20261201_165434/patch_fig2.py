from pathlib import Path
p=Path('sim/make_fig_v5_success_failure.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''"""V5 figure 2: success/failure cross-sections at fixed vs re-aimed poses."""''','''"""V5 figure 2: success/failure cross-sections.

The three panels share ONE fixed 0-deg scope pose (the best pose at L=24,
dx=0).  Panels (b),(c) re-evaluate that same pose at larger pull: the flap is
fully exposed, yet the fixed scope fails on incidence/centering.  Panel (d)
shows the same L=40 state with a 30-deg scope allowed to re-aim.
"""''')
s=s.replace('''CASES=[("(a) L=24 mm：30° 镜可达",24.0),("(b) L=32 mm：0° 镜仍失败",32.0),("(c) L=40 mm：0° 镜失败但 30° 可达",40.0)]

def row(delta,L):
    return next(r for r in g["rows"] if r["port"]==PORT_NAME and r["delta"]==delta and r["kappa"]==K and r["L"]==L)''','''REF=next(r for r in g["rows"] if r["port"]==PORT_NAME and r["delta"]==0.0
         and r["kappa"]==K and r["L"]==24.0)
REF_C=np.array(REF["tip"],float); REF_ROLL=float(REF["roll"])
CASES=[("(a) 固定 0° 镜，L=24",0.0,24.0,"fixed"),
       ("(b) 同一固定 0° 镜，L=32",0.0,32.0,"fixed"),
       ("(c) 同一固定 0° 镜，L=40",0.0,40.0,"fixed"),
       ("(d) L=40，允许 30° 镜重新摆位",30.0,40.0,"reaim")]

def row(delta,L):
    return next(r for r in g["rows"] if r["port"]==PORT_NAME and r["delta"]==delta and r["kappa"]==K and r["L"]==L)''')
s=s.replace('''def draw(ax,tag,delta,L):
    r=row(delta,L); P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=K)''','''def draw(ax,tag,delta,L,mode):
    r0=row(delta,L); P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=K)
    if mode=="fixed":
        C=REF_C; roll=REF_ROLL
        e=m.evaluate(P,C,PORT,0.0,roll,pos,nrm,kappa=K)
        r=dict(tip=C.tolist(),roll=roll,V=e["V"],theta=e["theta"],alpha=e["alpha"],
               beta=e["beta"],depth=e["depth"],cover=e["cover"],usable_hard=e["usable_hard"])
    else:
        r=r0''')
s=s.replace('''fig,axes=plt.subplots(1,3,figsize=(14.4,5.4),constrained_layout=True)
cells=[]
for ax,(tag,L),delta in zip(axes,CASES,(30.0,0.0,0.0)):
    r=draw(ax,tag,delta,L)
    cells.append(dict(tag=tag,delta=delta,L=L,port=PORT_NAME,kappa=K,
                      V=r["V"],theta=r["theta"],alpha=r["alpha"],hard=bool(r["usable_hard"])))
fig.suptitle("图 2  固定镜型与牵拉量下的成功/失败：θ 是视线与目标法向的夹角，α 是杆轴与视线的夹角",
             fontproperties=F.FONT_B,fontsize=11.6)''','''fig,axes=plt.subplots(1,4,figsize=(18.2,5.2),constrained_layout=True)
cells=[]
for ax,(tag,delta,L,mode) in zip(axes,CASES):
    r=draw(ax,tag,delta,L,mode)
    cells.append(dict(tag=tag,delta=delta,L=L,port=PORT_NAME,kappa=K,
                      V=r["V"],theta=r["theta"],alpha=r["alpha"],hard=bool(r["usable_hard"])))
fig.suptitle("图 2  同一固定 0° 镜：牵拉解除覆盖后，L=40 仍可能因入射角/构图失败；30° 镜重摆位可达",
             fontproperties=F.FONT_B,fontsize=11.2)''')
p.write_text(s,encoding='utf-8')
print('patched fig2')
