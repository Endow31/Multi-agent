from pathlib import Path
p=Path('sim/metrics_v5.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''    if derotate:
        head = derotated_head(axis, roll_deg)
    else:
        head = float(roll_deg)''','''    # The metric is the *residual horizon tilt after the chosen correction*,
    # not the absolute mechanical head angle.  With electronic derotation the
    # head is turned until the projected world vertical is up, so the residual
    # is zero by construction; without derotation the head is rigidly fixed to
    # the shaft and the residual is exactly the shaft roll.  Charging the
    # absolute roll angle even after derotation made a derotated 30 deg scope
    # look worse than a non-derotated one, and made the 0 deg upright branch
    # select a 180 deg flip.
    if derotate:
        roll = 0.0
        head = derotated_head(axis, roll_deg)
    else:
        roll = inplane_roll(axis, roll_deg, camera_roll=float(roll_deg))
        head = float(roll_deg)''')
p.write_text(t,encoding='utf-8')
print('patched metric')