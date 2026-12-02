import re, io, os
refs=io.open("report/_v4sections/refs.md",encoding="utf-8").read()
rn=sorted(set(int(x) for x in re.findall(r'^\[(\d+)\]',refs,re.M)))
print("refs",len(rn),rn[:5],rn[-5:])
# gather citations from reusable sections and v5 sections
files=[]
for d in ["report/_v4sections","report/_v5sections"]:
    for n in os.listdir(d):
        if n.endswith(".md") and n!="refs.md": files.append(os.path.join(d,n))
cited=set()
for f in files:
    s=io.open(f,encoding="utf-8").read()
    cited |= set(int(x) for x in re.findall(r'\[(\d+)\]',s))
print("cited",len(cited),"missing",sorted(set(rn)-cited))
