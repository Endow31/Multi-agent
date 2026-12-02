from pathlib import Path
import shutil
for d in (Path('sim')/'__pycache__', Path('tools')/'__pycache__'):
    if d.exists():
        shutil.rmtree(d)
        print('removed', d)
print('root:', [p.name for p in Path('.').iterdir() if p.is_file()])