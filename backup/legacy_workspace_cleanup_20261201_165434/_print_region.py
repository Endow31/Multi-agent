from pathlib import Path

s = Path("sim/scene_v6.py").read_text(encoding="utf-8-sig")
for key in ["def separation", "def rod_clearance", "n_strip = "]:
    i = s.find(key)
    print("=====", key, i)
    print(s[i:i+900])
