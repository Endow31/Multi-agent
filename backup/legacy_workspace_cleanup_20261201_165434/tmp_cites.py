from pathlib import Path
import re
D=Path('report/_v4sections')
allc=set()
for p in sorted(D.glob('*.md')):
 t=p.read_text(encoding='utf-8')
 body=re.sub(r'## 参考文献.*','',t,flags=re.S)
 body=re.sub(r'\$\$.*?\$\$',' ',body,flags=re.S); body=re.sub(r'\$[^$\n]*\$',' ',body)
 nums=set()
 for m in re.finditer(r'\[(\d+(?:\s*[,\-–]\s*\d+)*)\]',body):
  for part in re.split(r',',m.group(1)):
   part=part.strip()
   if re.match(r'^\d+[–-]\d+$',part):
    a,b=map(int,re.split(r'[–-]',part)); nums.update(range(a,b+1))
   elif part.isdigit(): nums.add(int(part))
 print(p.name,len(nums),sorted(nums))
 allc|=nums
print('ALL',len(allc),'missing',sorted(set(range(1,56))-allc))