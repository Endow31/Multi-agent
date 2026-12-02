import io
for n in ["sec4.md","sec6.md"]:
    s=io.open("report/_v5sections/"+n,encoding="utf-8").read()
    print("\n\n===== "+n+" =====\n")
    print(s)
