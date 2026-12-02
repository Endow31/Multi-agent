from pathlib import Path
import shutil
dest = Path('backup/legacy_v62_cleanup_20261202_045121/tools')
for n in ['_inv.py', '_sum.py', '_tree.py', '_final_summary.json',
          '_final_inventory.json']:
    p = Path('tools') / n
    if p.exists():
        shutil.move(str(p), str(dest / n))
        print('archived', n)