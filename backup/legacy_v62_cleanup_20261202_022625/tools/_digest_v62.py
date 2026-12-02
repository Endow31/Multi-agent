import json, os, math
R='sim/results'
def L(n): return json.load(open(os.path.join(R,n),encoding='utf-8'))
c=L('e62_v62_compare.json')
ms=c['methods']
methods=['B_fixed','B_fixed_off','B_serial','B_cam_only','C_no_roll','C_pareto']
print('wall',c['wall_sec'],'n',c['n_scenes'],'skipped',c['skipped_no_framing'])
print('method,succ,V,F,L,psi,drag,roll,theta,steps,wall,slow')
for m in methods:
    rows=ms[m]
    def mean(k): 
        v=[r[k] for r in rows if r.get(k) is not None]
        return sum(v)/len(v) if v else float('nan')
    print(m, '%.4f'%mean('hard'), '%.4f'%mean('V'), '%.4f'%mean('F_peak'), '%.3f'%mean('L_trocar'), '%.2f'%mean('psi'), '%.2f'%mean('drag'), '%.3f'%mean('roll'), '%.2f'%mean('theta'), '%.2f'%mean('steps'), '%.2f'%mean('wall'), ('%.3f'%mean('slow_sec') if m=='C_pareto' else '-'))
print('\nPORT SPLIT succ/V/F')
for p in c['ports']:
    print(p, end=' ')
    for m in methods:
        rows=[r for r in ms[m] if r['port']==p]
        print('%s:%.0f%%/%.3f/%.3f'%(m,100*sum(r['hard'] for r in rows)/len(rows), sum(r['V'] for r in rows)/len(rows), sum(r['F_peak'] for r in rows)/len(rows)), end='  ')
    print()
print('\nper-port steps')
for p in c['ports']:
    print(p, [(m, round(sum(r['steps'] for r in ms[m] if r['port']==p)/10,2)) for m in methods])

t=L('e62_v62_tradeoff.json')
print('\nTRADEOFF wall',t['wall_sec'])
for sid,s in t['scenes'].items():
    best=min([r for r in s['psi_sweep'] if r.get('valid')], key=lambda r:r['cost'])
    feas=[r for r in s['psi_sweep'] if r.get('valid') and r.get('hard')]
    nd=[p for p in s['frontier'] if p['feasible'] and not p['dominated']]
    print(sid,'lesion',s['lesion'],'umin',best['psi'],'cost',round(best['cost'],3),'V',round(best['V'],4),'F',round(best['F'],3),'#feas',len(feas),'#nd',len(nd),'baseline_serial',s['baselines']['serial'])
    print('   frontier', [(round(p['F'],3),round(p['L_trocar'],2),p['feasible'],p['dominated']) for p in s['frontier']])
    print('   weights', s.get('weight_sweep'))

g=L('e62_v62_grasp.json')
print('\nGRASP wall',g['wall_sec'],'scenes',list(g['scenes']))
for tagname in ['near','mid','far','slow','near_2d']:
    Fv=[];Ev=[];dr=[]
    for sid,s in g['scenes'].items():
        r=s['rows'][tagname]; Fv.append(r['F_fold']);Ev.append(r['eps_fold']);dr.append(r['drag_fold'])
    print(tagname,'F %.4f +/- %.4f'%(sum(Fv)/len(Fv), (sum((x-sum(Fv)/len(Fv))**2 for x in Fv)/len(Fv))**.5),'eps %.4f'%(sum(Ev)/len(Ev)),'drag %.2f'%(sum(dr)/len(dr)))
print('scene lesions',[(sid,s['lesion']) for sid,s in g['scenes'].items()])
# random
for sid,s in g['scenes'].items():
    r=s['rows']['random']; print('random',sid,'F %.4f sd %.4f succ %.3f drag %.2f'%(r['F_mean'],r['F_sd'],r['succ'],r['drag_mean']))
# psi per scene for slow
for sid,s in g['scenes'].items(): print('slow psi',sid,s['rows']['slow'].get('slow_psi'),'F',round(s['rows']['slow']['F_fold'],4))

tt=L('e62_v62_timing.json')
print('\nTIMING', tt['python'],tt['cpu_count'],tt['single_process'],tt['wall_sec'],'repeats',tt['repeats'])
print('slow',tt['slow_summary'])
print('fast', {k:(round(1000*v['mean'],3), round(1000*v['sd'],3)) for k,v in tt['fast'].items() if isinstance(v,dict)})
print('closure',tt['fast']['closure_error'],'sum_parts',tt['fast']['sum_parts'],'n',tt['fast']['n_steps'])

tr=L('e62_v62_trajectory.json')
print('\nTRAJ wall',tr['wall_sec'],'slow',tr['slow_sec'],'g_slow',tr['g_slow'],'g_nom',tr['g_nom'])
for k,v in tr['runs'].items():
    print(k,'n',len(v),'end V %.4f F %.4f cover %.4f theta %.2f psi %.2f d %.2f'%(v[-1]['V'],v[-1]['F'],v[-1]['cover'],v[-1]['theta'],v[-1]['psi'],v[-1]['depth']))
for k,v in tr['grasp_ablation'].items():
    print('abl',k,'n',len(v),'end V %.4f F %.4f roll %.3f cover %.4f theta %.2f psi %.2f'%(v[-1]['V'],v[-1]['F'],v[-1]['roll'],v[-1]['cover'],v[-1]['theta'],v[-1]['psi']))
print('init',tr['initial'])
print('slow_rows top', [(r.get('g'),round(r.get('F',0),3),round(r.get('drag',0),1)) for r in tr['slow_rows'][:5]])
