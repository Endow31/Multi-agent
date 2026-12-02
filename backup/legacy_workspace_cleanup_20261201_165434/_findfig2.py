from pathlib import Path
t=Path("sim/make_fig_v6_scene.py").read_text(encoding="utf-8").splitlines()
for i,l in enumerate(t,1):
    if "axs.text" in l or "axs.annotate" in l:
        print(i,l)
