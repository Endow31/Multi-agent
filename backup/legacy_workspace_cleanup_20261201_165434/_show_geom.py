from pathlib import Path

s = Path("sim/exp_v6_closed_loop.py").read_text(encoding="utf-8-sig").splitlines()
for i in range(85, 145):
    print("%4d %s" % (i + 1, s[i]))
