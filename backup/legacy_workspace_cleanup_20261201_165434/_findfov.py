from pathlib import Path
for i,l in enumerate(Path("sim/make_fig_v6_scene.py").read_text(encoding="utf-8").splitlines(),1):
    if "视场" in l or "FOV" in l or "fov" in l or "37" in l:
        print(i,l)
