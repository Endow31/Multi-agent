from pathlib import Path
for name in ["sec6.md","sec7.md","sec8.md"]:
    t=Path("report/_v6sections",name).read_text(encoding="utf-8")
    Path("_"+name+".txt").write_text(t,encoding="utf-8")
    print(name,len(t))
