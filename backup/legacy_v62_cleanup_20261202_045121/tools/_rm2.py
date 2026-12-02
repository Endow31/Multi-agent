from pathlib import Path
root = Path('.').resolve()
for name in ['_copy.txt', '_write_test.py']:
    p = root / name
    if p.exists():
        p.unlink()
        print('deleted', name)
p = root / '_aa.txt'
try:
    p.unlink()
    print('deleted _aa.txt')
except Exception as exc:
    print('LOCKED', exc)