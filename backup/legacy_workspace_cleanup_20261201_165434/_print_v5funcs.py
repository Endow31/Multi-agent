from pathlib import Path

s = Path("sim/scene_v5.py").read_text(encoding="utf-8-sig")
for key in ["def _pose_ok", "def _search_dirs", "def best_roll", "def upright_roll"]:
    i = s.find(key)
    print("=====", key, i)
    print(s[i:i+3600])
