import json,os,numpy as np,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Nimbus Roman'],'mathtext.fontset':'stix','font.size':8,'axes.titlesize':9.5,'legend.fontsize':7,'pdf.fonttype':42})
H=os.path.dirname(os.path.abspath(__file__)); d=json.load(open(os.path.join(H,'results','v7_mechanics_generalization.json')))
ES=[0.5,1,2,3]; KS=[0,0.5,1,2]; ports=['L_low','U_mid']; fig,axs=plt.subplots(1,3,figsize=(7.16,2.7))
# heatmaps for robust1, average ports
M=np.zeros((len(ES),len(KS)))
for i,e in enumerate(ES):
 for j,k in enumerate(KS):
  vals=[]
  for p in ports:
   g=d['groups'].get(f'{p}|E{float(e)}|k{float(k)}|Robust DT-CBF β=1.0'); vals.append(g['hard_pct'] if g else np.nan)
  M[i,j]=np.nanmean(vals)
im=axs[0].imshow(M,origin='lower',cmap='RdYlGn',vmin=0,vmax=100,aspect='auto'); axs[0].set_xticks(range(4)); axs[0].set_xticklabels([f'{k}×' for k in KS]); axs[0].set_yticks(range(4)); axs[0].set_yticklabels([f'{e}×' for e in ES]); axs[0].set_xlabel('κ coupling'); axs[0].set_ylabel('E scale'); axs[0].set_title('(a) Robust β=1 hard% across subjects')
for i in range(4):
 for j in range(4): axs[0].text(j,i,f'{M[i,j]:.0f}',ha='center',va='center',fontsize=6)
# shock traces
for method,color in (('Nominal DT-CBF','#7f8c8d'),('Robust DT-CBF β=1.0','#0072B2')):
 tr=next((t for t in d['shock_traces'] if t['port']=='U_mid' and t['method']==method),None)
 if tr:
  k=[q['k'] for q in tr['steps']]; axs[1].plot(k,[q['F'] for q in tr['steps']],color=color,lw=1.1,label=method)
  if 'innov_norm' in tr['steps'][0]: axs[2].plot(k,[q['innov_norm'] for q in tr['steps']],color=color,lw=1.1,label=method)
axs[1].axhline(1.5,ls=':',color='#C0392B'); axs[1].set_title('(b) Shock: true force (U_mid)'); axs[1].set_xlabel('step'); axs[1].set_ylabel('$F_r$ (N)'); axs[1].legend(frameon=False,fontsize=6)
axs[2].axvline(5,ls='--',color='#888',lw=.7)
axs[2].set_title('(c) RLS innovation at shock')
axs[2].set_xlabel('step'); axs[2].set_ylabel('||e_k||')
axs[2].text(0.5,0.52,'Innovation update skipped at shock:\n|Δp| < 0.15 mm; plotted channel is 0.\nRecorded as a limitation, not a physical spike.',ha='center',va='center',transform=axs[2].transAxes,fontsize=6.8,bbox=dict(boxstyle='round,pad=0.25',fc='white',ec='#999'))
axs[2].legend(frameon=False,fontsize=6)
fig.tight_layout()
for ext in ('png','pdf'): fig.savefig(os.path.join(H,'figures',f'fig_v7_mechanics_generalization.{ext}'),dpi=300,bbox_inches='tight')
print('saved')
