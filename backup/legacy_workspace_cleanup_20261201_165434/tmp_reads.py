from pathlib import Path
for n in ['sec6.md','sec11.md','sec13.md','sec2.md','sec4.md','sec5.md','sec8.md','sec9.md','sec10.md','sec12.md','appC.md']:
 p=Path('report/_v4sections')/n
 print('\n====',n,'====')
 print(p.read_text(encoding='utf-8'))