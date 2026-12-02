from pathlib import Path
p = Path("sim/make_fig_v6_scene.py")
t = p.read_text(encoding="utf-8")
for i, line in enumerate(t.splitlines(), 1):
    if any(s in line for s in ("37.5", "57.7", "label", "FOV", "fov")):
        print(i, line)
