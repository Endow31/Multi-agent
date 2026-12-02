from pathlib import Path
names=("§7.9","§7.10","§7.7","e55","e50","e51","e52","e53","e54","e56","e57","e58","e59","v5.1","v5.0","L^*","L=","o/8","/25","每格 25","45%","锁死","横移")
for p in sorted(Path("report/_v6sections").glob("*.md")):
    t=p.read_text(encoding="utf-8")
    for i,l in enumerate(t.splitlines(),1):
        if any(s in l for s in names):
            print(p.name, i, l)
