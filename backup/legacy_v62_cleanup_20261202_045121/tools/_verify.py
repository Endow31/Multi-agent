from pathlib import Path
import hashlib, json
root = Path('backup/v6.2_final_20261202_044928')
man = json.loads((root/'SHA256SUMS_v6.2.json').read_text(encoding='utf-8'))
bad=[]; miss=[]
for r in man['files']:
    p=root/r['path']
    if not p.exists(): miss.append(r['path'])
    elif hashlib.sha256(p.read_bytes()).hexdigest()!=r['sha256']: bad.append(r['path'])
print('count',man['count'],'missing',len(miss),'bad',len(bad))
for rel in ['report/TRO_report.md','report/TRO_report.html','report/TRO_report.docx']:
    a=Path(rel).read_bytes(); b=(root/rel).read_bytes()
    print(rel, hashlib.sha256(a).hexdigest()==hashlib.sha256(b).hexdigest())