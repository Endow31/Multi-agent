import io
p='report/_v6sections/sec6.md'
s=io.open(p,encoding='utf-8').read()
s=s.replace('17.87 ms/步','9.65 ms/步').replace('5.53 ms/步','8.92 ms/步').replace('1197 ms/步','808–995 ms/步').replace('§7.9','§7.7')
io.open(p,'w',encoding='utf-8',newline='\n').write(s)
print('ok')
