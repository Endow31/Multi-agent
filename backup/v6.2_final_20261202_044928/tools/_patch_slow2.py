from pathlib import Path
p = Path("sim/controller_v62.py")
s = p.read_text(encoding="utf-8")
# 1) clearance is a hard feasibility gate in the screen score
s = s.replace('''            if st.F_r < 0.02:
                continue
            score = (1.5 * cover + 1.1 * cover / st.F_r
                     - 0.045 * max(0.0, bed["displacement"] - 16.0)
                     - 0.020 * max(0.0, bed["tilt_deg"] - 18.0)
                     - 1.2 * st.eps_max)''', '''            if st.F_r < 0.02:
                continue
            # A grasp whose own fold already leaves the rod almost touching
            # the sheet is not a candidate: the fast layer would be unable to
            # repair that clearance without giving up the exposure.
            rod_clear = s62.rod_clearance(g, psi, rho, lateral, 0.0)
            if rod_clear < s62.MIN_ROD_TISSUE:
                continue
            score = (1.5 * cover + 1.1 * cover / st.F_r
                     - 0.045 * max(0.0, bed["displacement"] - 16.0)
                     - 0.020 * max(0.0, bed["tilt_deg"] - 18.0)
                     - 1.2 * st.eps_max
                     + 0.35 * min(rod_clear, 3.0))''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
