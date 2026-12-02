import hashlib, os, csv
root=r"backup\v6_pre_20261201_054201"
man=os.path.join(root,"MANIFEST_SHA256.csv")
print("manifest exists",os.path.exists(man))
if os.path.exists(man):
    rows=list(csv.DictReader(open(man,encoding="utf-8")))
    print("rows",len(rows), rows[0].keys() if rows else None)
    bad=[]; missing=[]
    for r in rows:
        p=os.path.join(root,r.get("path") or r.get("file") or "")
        if not os.path.exists(p): missing.append(p); continue
        h=hashlib.sha256(open(p,"rb").read()).hexdigest()
        if h!=(r.get("sha256") or r.get("hash")): bad.append(p)
    print("missing",len(missing),"bad",len(bad))
