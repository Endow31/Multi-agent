from pathlib import Path
import re
files=[p for p in Path('extracted').glob('*.txt') if 'report_clean' not in p.name and 'Cooperative' not in p.name and 'Learning-Based' not in p.name]
print(files)
p=files[0]
t=p.read_text(encoding='utf-8')
t=re.sub(r'(?<=[\u4e00-\u9fff，。；：、“”‘’（）《》！？—…%])\n(?=[\u4e00-\u9fff，。；：、“”‘’（）《》！？—…%A-Za-z0-9])','',t)
lines=t.split('\n')
out=[]
for ln in lines:
    s=ln.strip()
    if s:
        out.append(s)
    elif out and out[-1]!='':
        out.append('')
t='\n'.join(out)
t=re.sub(r'\n{3,}','\n\n',t)
Path('extracted/report_clean.txt').write_text(t,encoding='utf-8')
print('chars',len(t))
print(t[:15000])
