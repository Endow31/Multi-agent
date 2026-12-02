import os, json, shutil, datetime
arc='backup/legacy_v62_cleanup_20261202_022625'
moved=[]
for f in sorted(os.listdir('tools')):
    if not f.endswith('.py') or f.startswith('_'): continue
    if f in ('assemble_v62.py','build_report.py','docx_writer.py','math_to_html.py','math_to_text.py'): continue
    rel=os.path.join('tools',f); dst=os.path.join(arc,rel)
    os.makedirs(os.path.dirname(dst),exist_ok=True)
    sz=os.path.getsize(rel); shutil.move(rel,dst); moved.append((rel,sz))
# keep only the two build entry points plus libs; _build_* are required by build_report
print('moved',moved)
manifest=os.path.join(arc,'ARCHIVE_MANIFEST.json')
d=json.load(open(manifest,encoding='utf-8'))
d['files'] += [{'path':a,'bytes':b,'pass':'tools'} for a,b in moved]
d['count']=len(d['files'])
json.dump(d,open(manifest,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('total archived',d['count'])
