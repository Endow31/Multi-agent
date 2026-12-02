import io
for n in ["sec4.md","sec6.md","sec8.md","sec9.md","sec10.md","sec12.md","sec13.md"]:
    s=io.open("report/_v5sections/"+n,encoding="utf-8").read()
    print("\n\n===== "+n+" =====\n")
    print(s[:12000])
