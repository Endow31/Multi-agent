from pathlib import Path
p = Path("sim/scene_v6.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''def _pose_ok(port, delta, C, roll_deg, pos, nrm, psi, rho, kappa,
             require_hard, beta_range, derotate, down_only=True):''', '''def _pose_ok(port, delta, C, roll_deg, pos, nrm, psi, rho, kappa,
             require_hard, beta_range, derotate, down_only=True):''')
s = s.replace('''def search_pose(port, delta, psi, rho, kappa=1.0, s_range=(60.0, 240.0),
                polar_max=32.0, n_polar=8, n_az=24, n_s=25,
                beta_range=(20.0, 35.0), derotate=True, require_hard=True,
                refine=2):''', '''def search_pose(port, delta, psi, rho, kappa=1.0, s_range=(60.0, 240.0),
                polar_max=32.0, n_polar=8, n_az=24, n_s=25,
                beta_range=(20.0, 35.0), derotate=True, require_hard=True,
                refine=2, dx=0.0, dy=0.0):''')
s = s.replace('''    pos, nrm, target, target_n = target_patch(psi, rho, lam=kappa)
    if separation(pos, psi, rho)[0].mean() < 0.90:''', '''    pos, nrm, target, target_n = target_patch(psi, rho, dx=dx, dy=dy, lam=kappa)
    if separation(pos, psi, rho)[0].mean() < 0.90:''')
p.write_text(s, encoding="utf-8", newline="\n")
print("patched scene dx")
