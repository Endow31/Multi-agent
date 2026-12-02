import io
p = r"sim/scene_v5.py"
s = io.open(p, encoding="utf-8").read()

# 1) ports: store a clinical shaft elevation + azimuth of the DOWNWARD approach
old = '''# ---- ports: chosen by clinical access direction, not by which one "works" ----
# name: (position, nominal shaft elevation beta_deg, nominal azimuth az_deg)
#   umbilicus is at the patient's feet-side midline; the Calot triangle is
#   reached obliquely from below, so beta in 20-35 deg and the shaft arrives
#   from -x / +y.
PORTS = {
    "U_mid":   ([8.0, 10.0, 62.0], 28.0, 195.0),
    "U_left":  ([4.0, -22.0, 60.0], 25.0, 170.0),
    "U_right": ([12.0, 34.0, 64.0], 30.0, 215.0),
    "L_low":   ([2.0, 4.0, 52.0], 22.0, 185.0),
}'''
new = '''# ---- ports: clinical access direction (NOT tuned so that a scope "works") ----
# The umbilicus is at the patient's feet-side midline.  In laparoscopic
# cholecystectomy the scope is introduced obliquely and the shaft descends
# into the abdomen at beta ~ 20-35 deg for a shallow, "flat" approach.
# beta (elevation) is the angle of the shaft BELOW the horizontal, so the
# shaft direction is  a = (cos(beta)*cos(az), cos(beta)*sin(az), -sin(beta)).
PORTS = {
    "U_mid":   ([8.0, 10.0, 62.0], 28.0, 200.0),
    "U_left":  ([4.0, -22.0, 60.0], 25.0, 172.0),
    "U_right": ([12.0, 34.0, 64.0], 30.0, 222.0),
    "L_low":   ([2.0, 4.0, 52.0], 22.0, 190.0),
}


def access_dir(port_name, beta_deg=None, az_deg=None):
    """Unit shaft direction for a port's clinical approach (port -> tip)."""
    _, b0, a0 = PORTS[port_name]
    b = np.deg2rad(b0 if beta_deg is None else beta_deg)
    a = np.deg2rad(a0 if az_deg is None else az_deg)
    return np.array([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), -np.sin(b)], float)


def tip_on_access(port_name, t, beta_deg=None, az_deg=None, s_rel=1.0):
    """Tip position on the port's access ray, scaled so the line passes by t."""
    port = np.asarray(PORTS[port_name][0], float)
    u = access_dir(port_name, beta_deg, az_deg)
    v = np.asarray(t, float) - port
    s = float(v @ u) * float(s_rel)
    if s <= 5.0:
        return None
    return port + s * u'''
assert old in s
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ports + access_dir fixed")
