from pathlib import Path
p = Path('sim/scene_v5.py')
s = p.read_text(encoding='utf-8')
old = '''PORTS = {
    "U_mid":   ([8.0, 10.0, 62.0], 28.0, 200.0),
    "U_left":  ([4.0, -22.0, 60.0], 25.0, 172.0),
    "U_right": ([12.0, 34.0, 64.0], 30.0, 222.0),
    "L_low":   ([2.0, 4.0, 52.0], 22.0, 190.0),
}'''
new = '''def _port_from_roi(beta_deg, az_deg, shaft_mm, roi=None):
    """Trocar position that gives the requested clinical access ray.

    The port is placed on the ray from the target back towards the abdominal
    wall, so the shaft really has the stated elevation.  The previous draft
    specified the port and the direction independently; they were mirrored and
    the ray could not reach the ROI (s<0 for U_left, s=3 mm for U_mid).
    """
    r = ROI0 if roi is None else np.asarray(roi, float)
    b = np.deg2rad(beta_deg); a = np.deg2rad(az_deg)
    u = np.array([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), -np.sin(b)])
    return (r - float(shaft_mm) * u).tolist()


# Clinical laparoscopic-cholecystectomy access: shallow oblique insertion,
# beta = shaft elevation below the horizontal.  The four ports differ in
# azimuth and shaft length, not in whether a scope "happens to work".
PORTS = {
    "U_mid":   (_port_from_roi(28.0, 180.0, 110.0), 28.0, 180.0),
    "U_left":  (_port_from_roi(25.0, 158.0, 115.0), 25.0, 158.0),
    "U_right": (_port_from_roi(30.0, 202.0, 120.0), 30.0, 202.0),
    "L_low":   (_port_from_roi(22.0, 180.0,  95.0), 22.0, 180.0),
}'''
assert old in s
p.write_text(s.replace(old, new), encoding='utf-8')
print('ports patched')
