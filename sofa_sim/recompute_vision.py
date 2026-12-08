import json,os,numpy as np
from PIL import Image
from scipy.stats import pearsonr
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(H,'results'); p=os.path.join(R,'v7_vision_frontend_check.json'); d=json.load(open(p))
def masks(img):
 a=np.asarray(img.resize((320,320))).astype(np.int16); r,g,b=a[...,0],a[...,1],a[...,2]
 return {'gb':(g>45)&(g>r*1.12)&(g>b*1.10),
         'duct':(r>100)&(g>80)&(b<r*.65)&(r>b*1.6)&(g>b*1.5)&(np.abs(r-g)<75),
         'artery':(r>145)&(r>g*1.8)&(r>b*1.8)}
def cent(m):
 ys,xs=np.nonzero(m)
 return (float(xs.mean()*2),float(ys.mean()*2),float(len(xs))) if len(xs)>=15 else None
rows=[]
for x in d['rows']:
 pth=os.path.join(R,'vision_frames',f"{x['port']}_s{x['seed']}_{x['frame']}.png")
 if not os.path.exists(pth): continue
 mm=masks(Image.open(pth).convert('RGB')); cg=cent(mm['gb']); cd=cent(mm['duct']); ca=cent(mm['artery'])
 y=dict(x)
 if cd and ca:
  y['e_x_vis']=((cd[0]+ca[0])/2-320)/320; y['e_y_vis']=-((cd[1]+ca[1])/2-320)/320
  y['sep_px_vis']=float(np.hypot(cd[0]-ca[0],cd[1]-ca[1])); y['duct_area']=cd[2]; y['artery_area']=ca[2]
 else:
  y.pop('e_x_vis',None); y.pop('e_y_vis',None)
 rows.append(y)
pairs=[(x['e_x_vis'],x['e_x_true']) for x in rows if 'e_x_vis' in x]+[(x['e_y_vis'],x['e_y_true']) for x in rows if 'e_y_vis' in x]
a=np.array([q[0] for q in pairs]); b=np.array([q[1] for q in pairs])
d.update({'rows':rows,'mae':float(np.mean(np.abs(a-b))),'rmse':float(np.sqrt(np.mean((a-b)**2))),'pearson_r':float(pearsonr(a,b)[0]),'n_valid':len(a)})
json.dump(d,open(p,'w'),ensure_ascii=False,indent=2)
print('n',len(rows),'valid',len(a),'mae',d['mae'],'rmse',d['rmse'],'r',d['pearson_r'])
