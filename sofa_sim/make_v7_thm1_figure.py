#!/usr/bin/env python3
import json, os, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Nimbus Roman','DejaVu Serif'],
 'mathtext.fontset':'stix','font.size':9,'axes.titlesize':10,'axes.labelsize':9,'legend.fontsize':7.6,
 'pdf.fonttype':42,'ps.fonttype':42})
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,'results'); FIG=os.path.join(HERE,'figures')
d=json.load(open(os.path.join(RES,'v7_robust_cbf_sweep.json')))
scn='B2|U_mid'; tr={t['variant']:t['steps'] for t in d['traces'] if t['scenario']==scn}
fig,axs=plt.subplots(2,2,figsize=(7.16,4.9))
# A lambda
for name,color,ls in [('Robust_beta1.0','#0072B2','-'),('FullP_Robust_beta1.0','#D55E00','--')]:
 s=tr.get(name,[]); k=[q['k'] for q in s]
 if k:
  axs[0,0].plot(k,[q['lam_A'] for q in s],color=color,ls=ls,lw=1.2,label=name+' λmax(PA)')
  axs[0,0].plot(k,[q['lam_P'] for q in s],color=color,ls=':',lw=1.0,alpha=.8,label=name+' λmax(P)')
axs[0,0].set_title('(a) Covariance eigenvalue'); axs[0,0].set_xlabel('step k'); axs[0,0].set_ylabel('λmax')
axs[0,0].grid(alpha=.2,lw=.4)
# direct end labels avoid a legend covering the covariance curves
for _name,_c,_ls,_tx in [('Robust_beta1.0','#0072B2','-','Robust λA'),('Robust_beta1.0','#0072B2',':','Robust λP'),('FullP_Robust_beta1.0','#D55E00','--','Full-P λA'),('FullP_Robust_beta1.0','#D55E00',':','Full-P λP')]:
    _s=tr.get(_name,[])
    if _s:
        _k=[q['k'] for q in _s]; _y=[q['lam_A'] if _ls in ('-','--') else q['lam_P'] for q in _s]
        axs[0,0].text(_k[-1]+0.5,_y[-1],_tx,color=_c,fontsize=6.2,va='center')
axs[0,0].set_xlim(0,max([q['k'] for q in tr.get('Robust_beta1.0',[])]+[1])+9)
# B delta
s=tr.get('Robust_beta1.0',[])
if s:
 k=[q['k'] for q in s]; axs[0,1].plot(k,[q['delta_h'][0] for q in s],color='#D55E00',lw=1.2,label=r'$\delta_{F,k}$')
 axs[0,1].plot(k,[q['delta_h'][1] for q in s],color='#0072B2',lw=1.2,label=r'$\delta_{\varepsilon,k}$')
axs[0,1].set_title('(b) Adaptive margins (Robust β=1.0)'); axs[0,1].set_xlabel('step k'); axs[0,1].set_ylabel('margin')
axs[0,1].grid(alpha=.2,lw=.4)
_s=tr.get('Robust_beta1.0',[])
if _s:
    axs[0,1].text(_s[-1]['k']+0.5,_s[-1]['delta_h'][0],r'$\delta_F$',color='#D55E00',fontsize=7,va='center')
    axs[0,1].text(_s[-1]['k']+0.5,_s[-1]['delta_h'][1],r'$\delta_\varepsilon$',color='#0072B2',fontsize=7,va='center')
    axs[0,1].set_xlim(0,_s[-1]['k']+8)
# C force
for name,color,ls in [('Nominal','#7f8c8d','--'),('Robust_beta1.0','#0072B2','-')]:
 s=tr.get(name,[]); k=[q['k'] for q in s]
 if k: axs[1,0].plot(k,[q['F'] for q in s],color=color,ls=ls,lw=1.2,label=name)
axs[1,0].axhline(1.5,color='#D55E00',ls=':',lw=1.0,label='hard limit 1.50 N')
axs[1,0].set_title('(c) Force trajectory (B2 U_mid, seed 0)'); axs[1,0].set_xlabel('step k'); axs[1,0].set_ylabel('$F_r$ (N)')
axs[1,0].legend(frameon=False,fontsize=6.7); axs[1,0].grid(alpha=.2,lw=.4)
# D strain
for name,color,ls in [('Nominal','#7f8c8d','--'),('Robust_beta1.0','#0072B2','-')]:
 s=tr.get(name,[]); k=[q['k'] for q in s]
 if k: axs[1,1].plot(k,[q['eps'] for q in s],color=color,ls=ls,lw=1.2,label=name)
axs[1,1].axhline(.60,color='#D55E00',ls=':',lw=1.0,label='hard limit 0.60')
axs[1,1].set_title('(d) Strain trajectory'); axs[1,1].set_xlabel('step k'); axs[1,1].set_ylabel(r'$\varepsilon_{\max}$')
axs[1,1].legend(frameon=False,fontsize=6.7); axs[1,1].grid(alpha=.2,lw=.4)
fig.tight_layout()
for ext in ('png','pdf'):
 fig.savefig(os.path.join(FIG,f'fig_v7_thm1_convergence.{ext}'),dpi=300,bbox_inches='tight')
print('saved thm1 figure')
