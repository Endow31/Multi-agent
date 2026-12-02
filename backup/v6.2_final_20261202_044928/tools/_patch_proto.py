from pathlib import Path
p = Path("sim/protocol_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''        roll=float(e["roll"]), roll_res=float(e["roll_res"]),
        L_trocar=float(e["L_trocar"]), psi=float(e["psi"]),''', '''        roll=float(e["roll"]), roll_res=float(e["roll_res"]),
        L_trocar=float(e["L_trocar"]), psi=float(e["psi"]),
        clear_rod=float(e["clearance"]["rod_tissue"]),
        clear_scope=float(e["clearance"]["scope_tissue"]),
        clear_sight=float(e["clearance"]["sight_rod"]),''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
