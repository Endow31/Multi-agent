from pathlib import Path
p=Path('sim/exp_v5_roll.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''    # For delta=0 the optical axis is independent of roll.  Scanning the
    # circle then has two equivalent optima (+/-180 deg); picking -180 is a
    # degenerate branch, not a real horizon-upright roll.  Keep the canonical 0.
    if float(delta) <= 1e-9:
        return 0.0''','''    # For delta=0 the optical axis is independent of roll, but the camera head
    # still rotates with the shaft.  Scanning the circle gives two equivalent
    # image orientations (+/-180 deg), and -180 is the horizon-upright branch
    # for a shaft-mounted camera whose head is upside-down at roll=0.  Returning
    # the canonical 0 here was a degenerate-branch bug: it made "upright without
    # derotation" look perfectly level for a 0 deg scope.
''')
p.write_text(t,encoding='utf-8')
print('patched roll upright; removed early return')