from pathlib import Path
for base in ['sim', 'tools', 'figures', 'report', 'reference']:
    root = Path(base)
    n = sum(1 for p in root.rglob('*') if p.is_file())
    b = sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
    print(base, n, round(b/1e6, 1), 'MB')

print('\nroot files:')
for p in sorted(Path('.').glob('*')):
    if p.is_file():
        print(' ', p.name)
print('\nsim:')
for p in sorted(Path('sim').glob('*')):
    print(' ', p.name + ('/' if p.is_dir() else ''))
print('\ntools:')
for p in sorted(Path('tools').glob('*')):
    print(' ', p.name)
print('\nfigures:')
for p in sorted(Path('figures').glob('*')):
    print(' ', p.name)
print('\nreport:')
for p in sorted(Path('report').glob('*')):
    print(' ', p.name)