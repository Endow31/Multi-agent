from pathlib import Path
root=Path('.')
for p in sorted(root.iterdir()):
    print(p.name + ('/' if p.is_dir() else ''))