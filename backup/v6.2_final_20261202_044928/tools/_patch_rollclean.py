from pathlib import Path
p = Path("sim/metrics_v5.py")
s = p.read_text(encoding="utf-8")
print(s[:200])
