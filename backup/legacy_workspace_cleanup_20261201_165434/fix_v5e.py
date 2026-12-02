import io
p = r"sim/scene_v5.py"
s = io.open(p, encoding="utf-8").read()

start = s.index("def access_dir(")
end = s.index("_cache = np.load")
new_block = '''def access_dir(port_name, beta_deg=None, az_deg=None):
    """Unit shaft direction for a port's clinical approach (port -> tip).

    beta is the shaft ELEVATION above the horizontal (clinical convention:
    "shaft at 30 deg"), so
        a = (cos(beta)cos(az), cos(beta)sin(az), -sin(beta))
    A 20-35 deg approach is a shallow, flat laparoscope insertion.
    """
    _, b0, a0 = PORTS[port_name]
    b = np.deg2rad(b0 if beta_deg is None else beta_deg)
    a = np.deg2rad(a0 if az_deg is None else az_deg)
    return np.array([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), -np.sin(b)], float)


def tip_on_access(port_name, t, beta_deg=None, az_deg=None, s_rel=1.0):
    """Tip on the port's access ray; s_rel<1 pulls the tip back along the ray."""
    port = np.asarray(PORTS[port_name][0], float)
    u = access_dir(port_name, beta_deg, az_deg)
    v = np.asarray(t, float) - port
    s = float(v @ u) * float(s_rel)
    if s <= 5.0:
        return None
    return port + s * u


'''
s = s[:start] + new_block + s[end:]
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("access_dir fixed (elevation convention)")
