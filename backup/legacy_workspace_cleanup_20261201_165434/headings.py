import re,io
s=io.open('report/TRO_report.md',encoding='utf-8').read()
lines=s.splitlines()
for i,l in enumerate(lines,1):
 if re.match(r'^#{1,4} ',l): print(i,l)
