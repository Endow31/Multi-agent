import io, re
src = io.open("report/_v5sections/sec6.md", encoding="utf-8").read()
print(src.count("v5.1"))
for m in re.finditer("v5.1", src):
    print(m.start(), repr(src[m.start():m.start()+110]))
