from pathlib import Path

p = Path("report/_v6sections/header.md")
s = p.read_text(encoding="utf-8")
i = s.find("\u00a76.3")
j = s.find("\u00a76.7.3", i)
k = s.find("\uff0c", j)
new = ("\u00a76.3 \u63a7\u5236\u5411\u91cf\u7ef4\u6570\u3001"
       "\u00a76.7.3 \u65e7\u7275\u62c9\u53d8\u91cf\u516c\u5f0f")
s = s[:i] + new + s[k:]
p.write_text(s, encoding="utf-8")
print(s.find("5 \u7ef4"))
