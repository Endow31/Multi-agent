from pathlib import Path
lines = ['root/']
for p in sorted(Path('.').iterdir()):
    lines.append('  ' + p.name + ('/' if p.is_dir() else ''))
for p in sorted(Path('sim').iterdir()):
    lines.append('sim/' + p.name + ('/' if p.is_dir() else ''))
for p in sorted(Path('sim/results').iterdir()):
    lines.append('  ' + p.name)
for p in sorted(Path('figures').iterdir()):
    lines.append('figures/' + p.name)
for p in sorted(Path('figures/animations').iterdir()):
    lines.append('  ' + p.name)
for p in sorted(Path('report').iterdir()):
    lines.append('report/' + p.name)
for p in sorted(Path('tools').iterdir()):
    lines.append('tools/' + p.name)
print('\n'.join(lines))