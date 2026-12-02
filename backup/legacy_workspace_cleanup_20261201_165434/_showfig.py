from pathlib import Path
for i,l in enumerate(Path("sim/make_fig_v6_scene.py").read_text(encoding="utf-8").splitlines(),1):
    if 100 <= i <= 130:
        print(i,l)
