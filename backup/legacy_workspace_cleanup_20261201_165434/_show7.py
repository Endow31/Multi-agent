import io
lines = io.open("report/_v6sections/sec7.md", encoding="utf-8").read().splitlines()
for i in range(190, min(215, len(lines))):
    print("%4d: %s" % (i+1, lines[i]))
