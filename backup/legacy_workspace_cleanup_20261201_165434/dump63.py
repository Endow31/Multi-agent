import io,re
s=io.open('report/TRO_report.md',encoding='utf-8').read()
lines=s.splitlines()
for i in range(735,805): print('%4d %s'%(i+1,lines[i]))
