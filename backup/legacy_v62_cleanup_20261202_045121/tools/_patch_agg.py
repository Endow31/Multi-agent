from pathlib import Path
p = Path("sim/protocol_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''    keys = [k for k in rows[0] if isinstance(rows[0][k], (int, float, bool))]
    for k in keys:
        v = np.array([float(r[k]) for r in rows], float)''', '''    keys = [k for k in rows[0] if isinstance(rows[0][k], (int, float, bool))]
    # A metric that is undefined in some trial (e.g. incidence when nothing is
    # visible) must be skipped for the whole method, not silently crash.
    keys = [k for k in keys
            if all(isinstance(r.get(k), (int, float, bool)) for r in rows)]
    for k in keys:
        v = np.array([float(r[k]) for r in rows], float)''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
