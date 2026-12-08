import json,os,numpy as np
from PIL import Image
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Nimbus Roman'],'mathtext.fontset':'stix','font.size':8.5,'axes.titlesize':9.5,'legend.fontsize':7,'pdf.fonttype':42})
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(H,'results'); F=os.path.join(H,'figures')
d=json.load(open(os.path.join(R,'v7_vision_frontend_check.json'))); rows=d['rows']
# choose a frame with the largest visible duct+artery area
best=None
for f in os.listdir(os.path.join(R,'vision_frames')):
 if not f.endswith('.png') or '_dist' in f: continue
 im=Image.open(os.path.join(R,'vision_frames',f)).convert('RGB'); a=np.asarray(im.resize((320,320))).astype(np.int16); r,g,b=a[...,0],a[...,1],a[...,2]
 score=int(np.sum((r>100)&(g>80)&(b<r*.65)&(r>b*1.6)&(g>b*1.5))) + int(np.sum((r>145)&(r>g*1.8)&(r>b*1.8)))
 if best is None or score>best[0]: best=(score,f)
stem=best[1].replace('.png',''); rgb=Image.open(os.path.join(R,'vision_frames',stem+'.png')).convert('RGB'); dis=Image.open(os.path.join(R,'vision_frames',stem+'_dist.png')).convert('RGB')
# masks on downsampled (same as frontend)
a=np.asarray(dis.resize((320,320))).astype(np.int16); r,g,b=a[...,0],a[...,1],a[...,2]
masks={'GB':(g>45)&(g>r*1.12)&(g>b*1.10),'duct':(r>100)&(g>80)&(b<r*.65)&(r>b*1.6)&(g>b*1.5)&(np.abs(r-g)<75),'artery':(r>145)&(r>g*1.8)&(r>b*1.8)}
over=np.asarray(dis.resize((320,320))).copy()
over[masks['GB']]=(0,220,0); over[masks['duct']]=(255,220,0); over[masks['artery']]=(255,40,40)
fig,axs=plt.subplots(2,2,figsize=(7.16,4.2))
axs[0,0].imshow(rgb); axs[0,0].set_title('(a) SOFA RGB'); axs[0,1].imshow(dis); axs[0,1].set_title('(b) RGB + glare/brightness/noise')
axs[1,0].imshow(over); axs[1,0].set_title('(c) HSV masks (green/yellow/red)')
p=[(x['e_x_vis'],x['e_x_true']) for x in rows if 'e_x_vis' in x]; p+=[(x['e_y_vis'],x['e_y_true']) for x in rows if 'e_y_vis' in x]
p=np.asarray(p); axs[1,1].scatter(p[:,1],p[:,0],s=5,c='#0072B2',alpha=.5); lo=min(p.min(),-0.3); hi=max(p.max(),0.3); axs[1,1].plot([lo,hi],[lo,hi],'k--',lw=.7); axs[1,1].set_xlabel('geometric true $e$'); axs[1,1].set_ylabel('visual $e$'); axs[1,1].set_title(f'(d) Correlation r={d["pearson_r"]:.2f}, MAE={d["mae"]:.3f}')
for ax in axs.ravel(): ax.set_xticks([]); ax.set_yticks([]) if ax is not axs[1,1] else None
axs[1,1].set_xticks([]); axs[1,1].set_yticks([])
fig.tight_layout()
for ext in ('png','pdf'): fig.savefig(os.path.join(F,f'fig_v7_vision_frontend.{ext}'),dpi=300,bbox_inches='tight')
print('saved')
