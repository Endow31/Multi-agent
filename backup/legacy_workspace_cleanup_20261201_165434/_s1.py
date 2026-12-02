import io, os
p = "report/_v6sections/sec1.md"
s = io.open(p, encoding="utf-8").read()
s = s.replace("\u8fd9\u6d88\u9664\u4e86 v5.0 \u4e2d", "\u8fd9\u6d88\u9664\u4e86\u4e0a\u4e00\u7248\u4e2d")
s = s.replace("v6 \u4e0e v5 \u4e00\u6837", "v6")
s = s.replace("\u56fe 3(a)(b) \u7684\u989c\u8272", "\u56fe 3(a)(b)\uff08\u89c1 \u00a77.3\uff09\u7684\u989c\u8272")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("sec1 scrubbed")
