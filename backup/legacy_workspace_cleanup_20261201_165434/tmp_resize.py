import io
p='sim/make_fig_v5_scene.py'
t=io.open(p,encoding='utf-8').read()
t=t.replace('12.8,7.6','13.6,8.4')
t=t.replace('12.8,7.2','13.6,8.0')
io.open(p,'w',encoding='utf-8',newline='\n').write(t)
p='report/_v4sections/sec1.md'
t=io.open(p,encoding='utf-8').read()
t=t.replace('12.8,7.6','13.6,8.4')
# figure 1: add a schematic panel in the report source? keep as is for now
io.open(p,'w',encoding='utf-8',newline='\n').write(t)
print('resized')