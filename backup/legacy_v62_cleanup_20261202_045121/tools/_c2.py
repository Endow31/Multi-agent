from pathlib import Path
import shutil
for d in (Path('sim')/'__pycache__', Path('tools')/'__pycache__'):
    if d.exists():
        shutil.rmtree(d); print('removed', d)
p=Path('tools')/'_tree2.py'
if p.exists():
    shutil.move(str(p), 'backup/legacy_v62_cleanup_20261202_045121/tools/_tree2.py'); print('archived _tree2.py')