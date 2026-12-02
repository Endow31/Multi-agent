import io, json
t = io.open("report/_v6sections/header.md", encoding="utf-8").read()
i = t.find("\u00a76.3")
print(i)
print(json.dumps(t[i:i+90], ensure_ascii=True))
