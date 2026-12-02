import io,re
s=io.open('report/TRO_report.md',encoding='utf-8').read()
# print sections 0-1.2.5 keywords and 6.3 fully
for a,b in [(0,230),(700,810),(1045,1215)]:
 lines=s.splitlines()[a:b]
 print('\n====',a,b,'====')
 for i,l in enumerate(lines,a+1): print('%4d %s'%(i,l[:500]))
