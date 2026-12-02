from pathlib import Path
root = Path('.').resolve()
targets = [root/'figures/_crop33.png', root/'figures/_crop37.png',
           root/'_aa.txt', root/'_copy.txt', root/'_write_test.py']
for p in targets:
    if p.exists() and root in p.parents:
        p.unlink()
        print('deleted', p.relative_to(root))