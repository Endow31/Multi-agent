from pathlib import Path
t=Path("sim/make_fig_v6_scene.py").read_text(encoding="utf-8").splitlines()
for i in range(54,70):
    print(i+1,repr(t[i]))
