from pathlib import Path
for n in ['sec2.md','sec4.md','sec5.md','sec6.md']:
 t=(Path('report/_v4sections')/n).read_text(encoding='utf-8')
 print('\n====',n,'====')
 print(t)