from pathlib import Path
import shutil
src = Path('report/_v62sections')
dst = Path('backup/v6.2_final_20261202_044928/report/_v62sections')
for p in src.glob('*.md'):
    shutil.copy2(p, dst / p.name)
print('synced sections', len(list(src.glob('*.md'))))