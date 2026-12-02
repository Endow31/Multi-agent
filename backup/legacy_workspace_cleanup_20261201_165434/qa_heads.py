import io,re
s=io.open('sim/qa_report.py',encoding='utf-8').read()
for i,l in enumerate(s.splitlines(),1):
 if re.match(r'^(def |class |# ---)',l): print(i,l)
print('len',len(s.splitlines()))
