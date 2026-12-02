import io,re
s=io.open('report/TRO_report.md',encoding='utf-8').read()
for m in re.finditer(r'!\[([^\]]*)\]\(([^)]+)\)',s):
    print(m.group(1),'->',m.group(2))
