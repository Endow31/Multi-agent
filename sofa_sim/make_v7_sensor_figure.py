import json,os,numpy as np,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Nimbus Roman'],'mathtext.fontset':'stix','font.size':8.5,'axes.titlesize':9.5,'legend.fontsize':7,'pdf.fonttype':42})
H=os.path.dirname(os.path.abspath(__file__)); d=json.load(open(os.path.join(H,'results','v7_sensor_noise_stress.json')))
levels=['Clean','Mild (Hardware-Nominal)','Moderate (2x + 1-step delay)','Severe (3x + delay + 10% outlier)']; short=['Clean','Mild','Moderate','Severe']
methods=['Nominal DT-CBF','Robust DT-CBF β=1.0','Robust DT-CBF β=1.5']; colors=['#7f8c8d','#0072B2','#D55E00']
fig,axs=plt.subplots(1,3,figsize=(7.16,2.7))
for ax,metric,title,ylab in zip(axs,('hard','V','F_peak'),('(a) True hard-safety rate','(b) True visibility V','(c) True peak force'),('%','V','$F_{pk}$ (N)')):
 for m,c in zip(methods,colors):
  vals=[]
  for lv in levels:
   gs=[g for k,g in d['groups'].items() if '|'+lv+'|'+m in k]
   if metric=='hard': vals.append(np.mean([g['hard_pct'] for g in gs]))
   elif metric=='V': vals.append(np.mean([g['V']['mean'] for g in gs]))
   else: vals.append(np.mean([g['F_peak_N']['mean'] for g in gs]))
  ax.plot(range(4),vals,'o-',color=c,lw=1.2,ms=4,label=m)
 ax.set_xticks(range(4)); ax.set_xticklabels(short,rotation=15); ax.set_title(title); ax.set_ylabel(ylab); ax.grid(alpha=.2,lw=.4)
 if metric=='hard': ax.set_ylim(40,105)
 if metric=='F_peak': ax.axhline(1.5,ls=':',color='#C0392B',lw=1)
axs[0].legend(frameon=False,fontsize=6.5,loc='lower left')
fig.tight_layout()
for ext in ('png','pdf'): fig.savefig(os.path.join(H,'figures',f'fig_v7_sensor_noise_stress.{ext}'),dpi=300,bbox_inches='tight')
print('saved')
