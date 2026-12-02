import io, re
s=io.open("report/_v6sections/sec7.md",encoding="utf-8").read()
for m in re.finditer("240|140", s):
    print(m.start(), repr(s[m.start()-50:m.start()+70]))
