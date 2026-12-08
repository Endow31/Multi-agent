#!/usr/bin/env python3
import json, os, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Nimbus Roman','DejaVu Serif'],
 'mathtext.fontset':'stix','font.size':9,'axes.titlesize':10,'axes.labelsize':9,'legend.fontsize':8,
 'pdf.fonttype':42,'ps.fonttype':42})
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,'results'); FIG=os.path.join(HERE,'figures')
d=json.load(open(os.path.join(RES,'v7_clinical_metrics.json')))
methods=['B_fixed','B_serial_fair','C_pareto_3d','C_adaptive_nocbf','C_adaptive_cbf']
labels=['B_fixed','B_serial','C_pareto$_{3D}$','C_noCBF','C_CBF (ours)']
colors=['#7f8c8d','#e67e22','#8e44ad','#16a085','#2563eb']
rows=d['rows']; groups=d['groups']
fig,axs=plt.subplots(1,2,figsize=(7.16,3.0))
x=np.arange(len(methods))
med=[groups[m]['dsep_median_px'] for m in methods]; std=[]
for m in methods:
 v=[r['dsep_median_px'] for r in rows if r['method']==m and np.isfinite(r['dsep_median_px'])]
 std.append(np.std(v,ddof=1) if len(v)>1 else 0)
axs[0].bar(x,med,yerr=std,capsize=2.5,color=colors,edgecolor='white',lw=.4)
axs[0].set_xticks(x); axs[0].set_xticklabels(labels,rotation=20,ha='right')
axs[0].set_ylabel('Median 2-D separation (px)'); axs[0].set_title('(a) Duct–artery pixel separation')
axs[0].grid(axis='y',alpha=.2,lw=.4)
for i,v in enumerate(med): axs[0].text(i,v+1.5,f'{v:.0f}',ha='center',fontsize=7.5)
w=.36
r15=[groups[m]['clinical_resolvable_15_rate']*100 for m in methods]
r20=[groups[m]['dual_clip_2.0mm_rate']*100 for m in methods]
axs[1].bar(x-w/2,r15,w,color='#0072B2',label='resolvable ≥15 px')
axs[1].bar(x+w/2,r20,w,color='#D55E00',label='dual clip ≥5 mm, 2.0 mm clear')
axs[1].set_xticks(x); axs[1].set_xticklabels(labels,rotation=20,ha='right')
axs[1].set_ylim(0,112); axs[1].set_ylabel('pass rate (%)'); axs[1].set_title('(b) Clinical resolvability / clip window')
axs[1].grid(axis='y',alpha=.2,lw=.4)
handles,labels=axs[1].get_legend_handles_labels()
fig.legend(handles,labels,loc='lower center',ncol=2,frameon=True,edgecolor='#999',bbox_to_anchor=(0.5,0.005),fontsize=8)
fig.tight_layout(rect=(0,0.10,1,1))
for ext in ('png','pdf'):
 fig.savefig(os.path.join(FIG,f'fig_v7_clinical_metrics.{ext}'),dpi=300,bbox_inches='tight')
print('saved clinical figure')
