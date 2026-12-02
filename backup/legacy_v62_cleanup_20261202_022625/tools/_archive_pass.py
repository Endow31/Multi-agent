import os, glob, json, shutil, datetime
root=os.getcwd()
stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
arc=os.path.join(root,'backup','legacy_v62_cleanup_%s'%stamp)
keep_sim=set('''
tissue_3d_v62.py scene_v62.py controller_v62.py protocol_v62.py
exp_v62_compare.py exp_v62_tradeoff.py exp_v62_grasp.py exp_v62_timing.py exp_v62_trajectory.py
make_fig_v62.py make_ppt_animations_v62.py qa_report_v62.py
figstyle_v4.py scene_v5.py flap_v5.py metrics_v5.py rigid_scope.py
flap_v6.py scene_v6.py
'''.split())
keep_tools=set('''
assemble_v62.py build_report.py _build_html.py _build_docx.py docx_writer.py math_to_html.py math_to_text.py
'''.split())
moved=[]
for d,keep in (('sim',keep_sim),('tools',keep_tools)):
    for f in sorted(os.listdir(d)):
        p=os.path.join(d,f)
        if not os.path.isfile(p): continue
        if f in keep: continue
        rel=os.path.relpath(p,root)
        dst=os.path.join(arc,rel)
        os.makedirs(os.path.dirname(dst),exist_ok=True)
        sz=os.path.getsize(p)
        shutil.move(p,dst)
        moved.append((rel,sz))
# old figures not referenced by the v6.2 report
md=open('report/TRO_report.md',encoding='utf-8').read()
refs=set()
import re
for m in re.finditer(r'!\[[^\]]*\]\(([^)]+)\)',md):
    refs.add(os.path.basename(m.group(1)))
for p in sorted(glob.glob('figures/*')):
    if not os.path.isfile(p): continue
    b=os.path.basename(p)
    if b in refs: continue
    if b.endswith('.figdata.json') and b[:-len('.figdata.json')] in refs: continue
    rel=os.path.relpath(p,root); dst=os.path.join(arc,rel)
    os.makedirs(os.path.dirname(dst),exist_ok=True)
    sz=os.path.getsize(p); shutil.move(p,dst); moved.append((rel,sz))
# old results: keep e60-e68 and e62_v62_*; archive the rest
for p in sorted(glob.glob('sim/results/*')):
    if not os.path.isfile(p): continue
    b=os.path.basename(p)
    keep = b.startswith('e6') or b.startswith('e62_v62_')
    if keep: continue
    rel=os.path.relpath(p,root); dst=os.path.join(arc,rel)
    os.makedirs(os.path.dirname(dst),exist_ok=True)
    sz=os.path.getsize(p); shutil.move(p,dst); moved.append((rel,sz))
json.dump({'archive':os.path.relpath(arc,root),'count':len(moved),
           'by_dir':{},'files':[{'path':a,'bytes':b} for a,b in moved]},
          open(os.path.join(arc,'ARCHIVE_MANIFEST.json'),'w',encoding='utf-8'),
          ensure_ascii=False,indent=1)
from collections import Counter
print('archive',arc)
print('moved',len(moved))
print(Counter(os.path.dirname(a) for a,_ in moved))
