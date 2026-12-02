from pathlib import Path
for n in ['sec0.md','sec7.md','sec9.md','sec10.md','sec12.md','sec13.md','sec8.md']:
 print('\n====',n,'====')
 print((Path('report/_v4sections')/n).read_text(encoding='utf-8'))