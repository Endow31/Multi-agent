import json
from pathlib import Path
p=Path('report/TRO_report.md')
t=p.read_text(encoding='utf-8')
lines=t.splitlines()
secs=[('sec0',12,66),('sec1',67,230),('sec2',231,260),('sec3',261,383),('sec4',384,525),('sec5',526,712),('sec6',713,1046),('sec7',1047,1220),('sec8',1221,1294),('sec9',1295,1378),('sec10',1379,1394),('sec11',1395,1456),('sec12',1457,1486),('sec13',1487,1518),('refs',1519,1632),('appA',1633,1705),('appB',1706,1721),('appC',1722,len(lines))]
out=Path('report/_v4sections'); out.mkdir(exist_ok=True)
for name,a,b in secs:
 (out/(name+'.md')).write_text('\n'.join(lines[a-1:b])+'\n',encoding='utf-8')
print('saved',len(secs))