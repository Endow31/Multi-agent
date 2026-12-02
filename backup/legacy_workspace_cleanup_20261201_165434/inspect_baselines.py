import json
for f in ['e48_closed_loop.json','e37_baselines.json']:
 try:
  d=json.load(open('sim/results/'+f,encoding='utf-8'))
  print(f,d.keys())
  if 'results' in d:
   for k,v in d['results'].items(): print(' ',k,v.get('succ'),v.get('meanV'),len(v.get('rows',[])))
 except Exception as e: print(e)
