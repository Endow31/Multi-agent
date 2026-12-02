from pathlib import Path
t=Path('report/_v4sections/appB.md').read_text(encoding='utf-8')
print(t)
print('\n--- refs first/last ---')
r=Path('report/_v4sections/refs.md').read_text(encoding='utf-8').splitlines()
print('\n'.join(r[:8])); print('...'); print('\n'.join(r[-6:]))