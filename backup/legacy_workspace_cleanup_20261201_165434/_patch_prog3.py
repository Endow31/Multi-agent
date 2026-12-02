from pathlib import Path
p = Path("sim/exp_v6_closed_loop.py")
s = p.read_text(encoding="utf-8")
s = s.replace('max(0.0, 0.90 - g["progress"]) * 8.0,', 'max(0.0, 1.0 - g["progress"]) * 8.0,')
p.write_text(s, encoding="utf-8", newline="\n")
print("patched")
