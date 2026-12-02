from pathlib import Path
p = Path("sim/exp_v6_grid.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''                        exposed = float(s6.separation(t, psi, rho)[0].mean())
                        gaps, cov = s6.sheet_gaps(t, psi, rho)''', '''                        exposed = float(s6.separation(pos, psi, rho)[0].mean())
                        gaps, cov = s6.sheet_gaps(pos, psi, rho)''')
p.write_text(s, encoding="utf-8", newline="\n")

p = Path("sim/exp_v6_pure.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''PSI_REF = 56.0
''', '')
s = s.replace('''            ref = s6.search_pose(port, DELTA, PSI_REF, rho, kappa=kappa,
                                 require_hard=False, refine=1)''', '''            psi_ref = None
            for psi0 in PSIS:
                pos0, _, _, _ = s6.target_patch(psi0, rho, lam=kappa)
                if s6.separation(pos0, psi0, rho)[0].mean() >= 0.90:
                    psi_ref = float(psi0)
                    break
            if psi_ref is None:
                psi_ref = 150.0
            ref = s6.search_pose(port, DELTA, psi_ref, rho, kappa=kappa,
                                 require_hard=False, refine=1)''')
s = s.replace('''                exposed = float(s6.separation(t, psi, rho)[0].mean())
                e_fixed = (None if C_ref is None else''', '''                exposed = float(s6.separation(pos, psi, rho)[0].mean())
                e_fixed = (None if C_ref is None else''')
s = s.replace('''                          covered=float(s6.sheet_gaps(t, psi, rho)[1].mean()),''', '''                          covered=float(s6.sheet_gaps(pos, psi, rho)[1].mean()),''')
s = s.replace('''                    kappa=float(kappa), rho=float(rho), psi=float(psi),
                    exposed=exposed,''', '''                    kappa=float(kappa), rho=float(rho), psi=float(psi),
                    exposed=exposed, psi_ref=float(psi_ref),''')
s = s.replace('''               kappas=KAPPAS, psi_ref=PSI_REF, rows=rows,''', '''               kappas=KAPPAS, rows=rows,''')
p.write_text(s, encoding="utf-8", newline="\n")

p = Path("sim/exp_v6_switch.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''            exposed = float(s6.separation(t, psi, RHO)[0].mean())
            e = s6.search_pose(port, DELTA, psi, RHO, kappa=KAPPA,
                               require_hard=False, refine=1) if exposed >= 0.90 else None
            # The search uses the centered ROI; re-evaluate the found pose on
            # the shifted patch so dx is not silently ignored.
            if e is not None:
                e2 = s6.evaluate(np.asarray(e["tip"], float), port, DELTA,
                                 float(e["roll"]), pos, nrm, psi, RHO, kappa=KAPPA)
            else:
                e2 = None''', '''            exposed = float(s6.separation(pos, psi, RHO)[0].mean())
            e2 = None
            tip = None
            roll = None
            if exposed >= 0.90:
                # Search on the SHIFTED patch: dx is an explicit surgical
                # attention switch, so the pose must be chosen for the new ROI.
                e2 = s6.search_pose(port, DELTA, psi, RHO, kappa=KAPPA,
                                    dx=dx, require_hard=False, refine=1)
                if e2 is not None:
                    tip = np.asarray(e2["tip"], float).tolist()
                    roll = float(e2["roll"])''')
s = s.replace('''                tip=None if e is None else np.asarray(e["tip"], float).tolist(),
                roll=None if e is None else float(e["roll"])))''', '''                tip=tip, roll=roll))''')
p.write_text(s, encoding="utf-8", newline="\n")
print("patched grid/pure/switch")
