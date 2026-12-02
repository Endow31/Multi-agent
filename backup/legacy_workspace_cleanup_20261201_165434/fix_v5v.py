from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
start=s.index('PORTS = {'); end=s.index('def access_dir(')
new='''PORTS = {
    # x: patient's right (towards the gallbladder); y: across the abdomen;
    # z: height above the bed.  The umbilicus is at low x and mid y, the Calot
    # triangle at high x, so the scope always looks obliquely down and across.
    "U_mid":   (_port_from_roi(28.0, 180.0, 170.0), 28.0, 180.0),
    "U_left":  (_port_from_roi(25.0, 158.0, 170.0), 25.0, 158.0),
    "U_right": (_port_from_roi(30.0, 202.0, 175.0), 30.0, 202.0),
    "L_low":   (_port_from_roi(22.0, 180.0, 150.0), 22.0, 180.0),
}


'''
p.write_text(s[:start]+new+s[end:],encoding='utf-8')
print('ports reapplied')
