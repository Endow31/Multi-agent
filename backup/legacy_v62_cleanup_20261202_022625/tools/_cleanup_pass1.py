import os, glob, shutil, json
root=os.getcwd()
deleted=[]
# 1) root-level scratch files created during this build
for pat in ('_*','qa_out.txt'):
    for p in glob.glob(os.path.join(root,pat)):
        if os.path.isfile(p):
            try:
                n=os.path.getsize(p); os.remove(p); deleted.append((os.path.relpath(p,root),n,'scratch'))
            except Exception as e:
                print('LOCKED',p,e)
# 2) pycache / pyc outside backup
for d in glob.glob(os.path.join(root,'**','__pycache__'),recursive=True):
    if os.path.relpath(d,root).startswith('backup'): continue
    for f in glob.glob(os.path.join(d,'*')):
        try: deleted.append((os.path.relpath(f,root),os.path.getsize(f),'pycache')); os.remove(f)
        except Exception as e: print('LOCKED',f,e)
    try: os.rmdir(d)
    except Exception as e: print('DIR',d,e)
for p in glob.glob(os.path.join(root,'**','*.pyc'),recursive=True):
    if os.path.relpath(p,root).startswith('backup'): continue
    try: deleted.append((os.path.relpath(p,root),os.path.getsize(p),'pyc')); os.remove(p)
    except Exception as e: print('LOCKED',p,e)
# 3) tmp/temp/bak/log outside backup
for ext in ('*.tmp','*.temp','*.bak','*.log','*~','*.tmp.png'):
    for p in glob.glob(os.path.join(root,'**',ext),recursive=True):
        rel=os.path.relpath(p,root)
        if rel.startswith('backup'): continue
        try: deleted.append((rel,os.path.getsize(p),'temp')); os.remove(p)
        except Exception as e: print('LOCKED',p,e)
# 4) stale v6.1 animation artifacts in figures/animations (superseded by v6.2, not in manifest)
manifest=json.load(open('figures/animations/animations_manifest.json',encoding='utf-8'))
keep=set()
for a in manifest['animations']:
    keep.update(os.path.basename(a[k]) for k in ('mp4','gif','preview'))
keep.add('animations_manifest.json')
for f in glob.glob('figures/animations/*'):
    b=os.path.basename(f)
    if b in keep: continue
    try: deleted.append((os.path.relpath(f,root),os.path.getsize(f),'stale-anim')); os.remove(f)
    except Exception as e: print('LOCKED',f,e)
json.dump([{'path':p,'bytes':n,'kind':k} for p,n,k in deleted],open('tools/_cleanup_deleted_v62.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('deleted',len(deleted),'files; bytes',sum(n for _,n,_ in deleted))
from collections import Counter
print(Counter(k for _,_,k in deleted))
