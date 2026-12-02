from pathlib import Path
for name in ["sec4.md","sec5.md","sec6.md","sec7.md","sec8.md"]:
    print("\n" + "="*25 + " " + name + " " + "="*25)
    print(Path("report/_v6sections", name).read_text(encoding="utf-8"))
