from pathlib import Path

s = Path("sim/scene_v6.py").read_text(encoding="utf-8-sig")
i = s.find("def search_pose")
print(s[i:i+1400])
