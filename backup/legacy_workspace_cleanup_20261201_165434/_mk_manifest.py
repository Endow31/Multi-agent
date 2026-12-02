import os,hashlib,csv
root=r'backup\v6_pre_20261201_054201'
rows=[]
for d,_,fs in os.walk(root):
    for f in fs:
        p=os.path.join(d,f)
        h=hashlib.sha256(open(p,'rb').read()).hexdigest()
        rows.append((os.path.relpath(p,root).replace('\\','/'),os.path.getsize(p),h))
with open(os.path.join(root,'MANIFEST_SHA256.csv'),'w',newline='',encoding='utf-8') as fh:
    w=csv.writer(fh); w.writerow(['path','bytes','sha256']); w.writerows(rows)
print(len(rows))
