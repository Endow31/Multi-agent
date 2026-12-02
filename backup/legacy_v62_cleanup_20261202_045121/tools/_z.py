from pathlib import Path
for p in sorted(Path('figures/animations').glob('*')):
    print(p.name, p.stat().st_size)
print('backup dirs', len([p for p in Path('backup').iterdir() if p.is_dir()]))