from pathlib import Path
p = Path("sim/controller_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''            rod_clear = s62.rod_clearance(g, psi, rho, lateral, 0.0)
            if rod_clear < s62.MIN_ROD_TISSUE:
                continue''', '''            rod_clear = s62.rod_clearance(g, psi, rho, lateral, 0.0)
            if rod_clear < s62.DESIGN_ROD_MARGIN:
                continue''', 1)
s = s.replace('''                     + 0.35 * min(rod_clear, 3.0))''', '''                     + 0.8 * min(rod_clear, 3.0))''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
