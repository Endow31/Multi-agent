from pathlib import Path
lines = []
def add(p, pre=''):
    for q in sorted(Path(p).iterdir()):
        lines.append(pre + q.name + ('/' if q.is_dir() else ''))
lines.append('root/')
for p in sorted(Path('.').iterdir()):
    if p.is_file():
        lines.append('  ' + p.name)
    elif p.name != 'backup':
        lines.append('  ' + p.name + '/')
for sub in ['report','figures','figures/animations','tools','sim','sim/results','reference']:
    lines.append(sub + '/')
    for q in sorted(Path(sub).iterdir()):
        if q.is_file():
            lines.append('  ' + q.name)
        else:
            lines.append('  ' + q.name + '/')
print('\n'.join(lines))