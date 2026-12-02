from pathlib import Path
for n in ['sec2.md','sec4.md','sec5.md','sec6.md','sec8.md','sec9.md','sec10.md','sec11.md','sec12.md','sec13.md','appA.md','appC.md']:
 p=Path('report/_v4sections')/n
 t=p.read_text(encoding='utf-8')
 print('\n====',n,len(t),'====')
 for i,l in enumerate(t.splitlines(),1):
  if any(k in l for k in ['v4','v3.1','18/48','10/28','12/28','45%','横移','图 9','图 10','100% vs 20%','25 步','e4','图 8','图 7']): print(f'{i}: {l[:220]}')