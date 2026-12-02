from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
old=s[s.index('# Clinical laparoscopic-cholecystectomy access:'):s.index('def access_dir(')]
new='''# Clinical laparoscopic-cholecystectomy access.  beta is the shaft elevation
# (below horizontal); az is the azimuth of the *forward* shaft direction.  The
# umbilicus (x~0 in this bed frame) is behind the Calot triangle (x~38), so a
# flat approach looks in the -x direction.  Each port is placed on that access
# ray at a realistic shaft length; it is NOT tuned so that a scope "works".
PORTS = {
    "U_mid":   (_port_from_roi(28.0, 180.0, 170.0), 28.0, 180.0),
    "U_left":  (_port_from_roi(25.0, 198.0, 175.0), 25.0, 198.0),
    "U_right": (_port_from_roi(30.0, 162.0, 180.0), 30.0, 162.0),
    "L_low":   (_port_from_roi(22.0, 180.0, 150.0), 22.0, 180.0),
}


'''
p.write_text(s.replace(old,new),encoding='utf-8')
print('ports moved out')
