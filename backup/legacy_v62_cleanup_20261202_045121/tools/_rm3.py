from pathlib import Path
root = Path('.').resolve()
for name in ['_copy.txt', '_write_test.py', '_aa.txt']:
    p = root / name
    try:
        if p.exists():
            p.unlink()
            print('deleted', name)
    except Exception as exc:
        print('LOCKED', name, exc)