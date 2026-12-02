from pathlib import Path
p = Path("sim/exp_v6_closed_loop.py")
s = p.read_text(encoding="utf-8")
s = s.replace("progress=float(progress.mean()), shaft_clear=shaft_clear,", "progress=float(progress.min()), shaft_clear=shaft_clear,")
p.write_text(s, encoding="utf-8", newline="\n")
print("patched")
