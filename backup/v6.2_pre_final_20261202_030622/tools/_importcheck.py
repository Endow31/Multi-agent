import os, sys, importlib, traceback
root=os.getcwd(); sim=os.path.join(root,'sim'); tools=os.path.join(root,'tools')
sys.path[:0]=[sim,tools,root]
bad=[]
for d in ('sim','tools'):
    for f in sorted(os.listdir(d)):
        if not f.endswith('.py') or f.startswith('_'): continue
        mod=f[:-3]
        try: importlib.import_module(mod)
        except Exception as e:
            bad.append((d+'/'+f, type(e).__name__, str(e)))
print('imported', sum(1 for d in ('sim','tools') for f in os.listdir(d) if f.endswith('.py') and not f.startswith('_')), 'modules')
for b in bad: print('FAIL',b)
sys.exit(1 if bad else 0)
