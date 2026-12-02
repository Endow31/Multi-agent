from pathlib import Path
for n in ['sec11.md','sec13.md','sec8.md','sec9.md','sec10.md']:
 print('\n====',n,'====')
 print((Path('report/_v4sections')/n).read_text(encoding='utf-8'))