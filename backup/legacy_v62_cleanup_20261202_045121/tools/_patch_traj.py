from pathlib import Path
p = Path("sim/exp_v62_trajectory.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''                L=float(e["L_trocar"]), hard=bool(e["usable_hard"]),''', '''                L=float(e["L_trocar"]), hard=bool(e["usable_hard"]),
                clear_rod=float(e["clearance"]["rod_tissue"]),
                clear_scope=float(e["clearance"]["scope_tissue"]),
                clear_sight=float(e["clearance"]["sight_rod"]),''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
