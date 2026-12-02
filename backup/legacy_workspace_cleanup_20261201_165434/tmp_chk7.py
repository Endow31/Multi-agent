from pathlib import Path
t=Path('report/_v5sections/sec7.md').read_text(encoding='utf-8')
for h in ['| κ | 镜型 | 硬达标','| κ | 镜型 | dx=0','| 镜型 | κ=0','| 镜型 | 瞄准+消旋']:
 i=t.find(h); j=t.find('\n\n',i); print(t[i:j] if j>i else t[i:i+900]); print('---')