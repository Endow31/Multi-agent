import re,io
s=io.open('report/TRO_report.md',encoding='utf-8').read()
for pat in ['横移镜尖','45%','z=-0.6','z = -0.6','锁死','横移','自由瞄准','v4']:
 print('\nPAT',pat)
 for m in re.finditer(pat,s):
  a=s.rfind('\n',0,max(0,m.start()-100)); b=s.find('\n',m.end()+120)
  print('line',s.count('\n',0,m.start())+1,repr(s[a:b][:360]))
