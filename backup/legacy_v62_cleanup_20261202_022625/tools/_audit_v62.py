import os, re, json, glob
root = os.getcwd()
active = [
 'sim/tissue_3d_v62.py','sim/scene_v62.py','sim/controller_v62.py','sim/protocol_v62.py',
 'sim/exp_v62_compare.py','sim/exp_v62_tradeoff.py','sim/exp_v62_grasp.py',
 'sim/exp_v62_timing.py','sim/exp_v62_trajectory.py','sim/make_fig_v62.py',
 'sim/make_ppt_animations_v62.py','sim/qa_report_v62.py',
 'tools/assemble_v62.py','tools/build_report.py','tools/_build_html.py','tools/_build_docx.py',
 'tools/docx_writer.py','tools/math_to_html.py','tools/math_to_text.py',
]
seen=set(); order=[]
def walk(p):
    if p in seen or not os.path.exists(p): return
    seen.add(p); order.append(p)
    txt=open(p,encoding='utf-8',errors='replace').read()
    for m in re.finditer(r'^\s*(?:from\s+([\w\.]+)\s+import|import\s+([\w\.]+))', txt, re.M):
        mod=(m.group(1) or m.group(2)).split('.')[0]
        for cand in ('sim/'+mod+'.py','tools/'+mod+'.py',mod+'.py'):
            if os.path.exists(cand): walk(cand)
for a in active: walk(a)
print('DEPENDENCY CLOSURE (%d):'%len(order))
for p in order: print(' ',p)
print('\nFILE READS (json/open/path literals):')
for p in order:
    txt=open(p,encoding='utf-8',errors='replace').read()
    for m in re.finditer(r'["\']((?:sim/results|figures|report|reference)/[^"\']+)["\']', txt):
        print(' ',p,'->',m.group(1))
print('\nREPORT IMAGE REFS:')
md=open('report/TRO_report.md',encoding='utf-8').read()
for m in re.finditer(r'!\[[^\]]*\]\(([^)]+)\)', md): print(' ',m.group(1))
print('\nRESULT FILES e60-e68:')
for f in sorted(glob.glob('sim/results/e6*')):
    print(' ',f, os.path.getsize(f))
