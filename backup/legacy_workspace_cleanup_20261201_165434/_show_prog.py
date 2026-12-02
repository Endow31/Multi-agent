from pathlib import Path

s = Path("sim/scene_v6.py").read_text(encoding="utf-8-sig")
i = s.find("def exposure_progress")
print(s[i:i+1200])
