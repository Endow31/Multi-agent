from pathlib import Path
p=Path('sim/scene_v5.py'); s=p.read_text(encoding='utf-8')
start=s.index('PORTS = {'); end=s.index('def access_dir(')
new='''PORTS = {
    # Umbilicus is at low x and mid y; the Calot triangle/ROI at high x.  The
    # shaft therefore comes in from the feet side, 20-35 deg above the bed and
    # across the abdomen -- the flat, oblique approach of laparoscopy.
    "U_mid":   (_port_from_roi(28.0, 0.0, 235.0), 28.0, 0.0),
    "U_left":  (_port_from_roi(25.0, 18.0, 225.0), 25.0, 18.0),
    "U_right": (_port_from_roi(30.0, -18.0, 240.0), 30.0, -18.0),
    "L_low":   (_port_from_roi(22.0, 0.0, 205.0), 22.0, 0.0),
}


'''
p.write_text(s[:start]+new+s[end:],encoding='utf-8')
print('ports fixed side')
