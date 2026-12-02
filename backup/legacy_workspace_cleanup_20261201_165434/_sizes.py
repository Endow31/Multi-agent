from pathlib import Path
root=Path('.')
for d in ['sim','sim/results','figures','report','tools']:
    p=root/d
    files=[f for f in p.rglob('*') if f.is_file()]
    print(d, len(files), round(sum(f.stat().st_size for f in files)/1024/1024,1), 'MB')
