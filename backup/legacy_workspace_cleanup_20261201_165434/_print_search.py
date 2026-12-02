from pathlib import Path

s = Path("sim/scene_v5.py").read_text(encoding="utf-8-sig")
for key in ["def search_pose", "def _score", "def target_patch", "class RigidScope"]:
    i = s.find(key)
    print("=====", key, i)
    print(s[i:i+4200])
