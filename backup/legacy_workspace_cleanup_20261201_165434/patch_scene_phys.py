from pathlib import Path
p=Path('sim/scene_v5.py')
s=p.read_text(encoding='utf-8')
# docstring note
s=s.replace('''2. ROI COUPLING.  v4 moved the target by an arbitrary 45% of the flap motion and
   hard-locked z.  V5 couples the target to the retracted tissue through a weak
   elastic fascia spring with stiffness ratio lam = k_bed / k_fascia:
       x_roi = argmin |x-x_free|^2 + lam*|x - S(x_roi)|
   In-plane translation and tilt emerge from the geometry of the pulled flap
   (a smooth, symmetric pull gives translation and roll, not pitch); lam=1 is
   the fully-coupled kappa=1 case, lam=0 the fixed-bed kappa=0 case.  Nothing is
   hand-tuned per component, and z is not pinned.''','''2. ROI COUPLING.  v4 moved the target by an arbitrary 45% of the flap motion and
   hard-locked z.  V5 uses two *explicit and kinematically separate* boundary
   conditions, plus a physical interpolation between them:
       kappa=0 : deep fixed bed.  The marker is in the Calot bed, normal +z;
                 its lateral position is set by the surgical field, z is free.
       kappa=1 : surface-attached marker.  The marker is a material point of the
                 retracted sheet.  Its position AND normal come from the local
                 material frame of the flap; it rises, translates and tilts
                 naturally with the pull, with no 45% discount and no locked z.
   The earlier draft tried to interpolate position and normal between these two
   with one scalar; that is not a force balance and was removed.''')
s=s.replace('''    kappa=0 : deep fixed bed.  Normal +z, target translates in-plane by the
              surgeon's requested (dx,dy), z not pinned.
    kappa=1 : surface-attached marker.  The ROI is a material point of the
              retracted sheet; it inherits the sheet's translation and normal,
              and is lifted off the sheet by a small standoff so it is a
              visible plaque on the surface rather than a point buried in the
              membrane.  No 45%% discount and no locked z: a marker on a steep
              sheet is kept as a genuine failure boundary condition.
    Intermediate kappa interpolates between the two states.''','''    kappa is kept as a diagnostic 0/1 boundary-condition switch, not a
    discount factor.  Callers must pass exactly 0 or 1 for v5 evidence.

    kappa=0 : deep fixed bed.  Normal +z, target translates in-plane by the
              surgeon's requested (dx,dy), z not pinned.
    kappa=1 : surface-attached marker.  The ROI is a material point of the
              retracted sheet; it inherits the sheet's translation and normal,
              and is lifted off the sheet by a small standoff so it is a
              visible plaque on the surface rather than a point buried in the
              membrane.  No 45%% discount and no locked z: a marker on a steep
              sheet is kept as a genuine failure boundary condition.
    Any other kappa is rejected: a linear blend of two boundary conditions is a
    modelling shortcut, not a force balance, and must not be reported as one.''')
s=s.replace('''    lam = float(np.clip(lam, 0.0, 1.0))
    near = ROI0 + np.array([dx, dy, 0.0])''','''    lam = float(lam)
    if abs(lam) > 1e-12 and abs(lam - 1.0) > 1e-12:
        raise ValueError("v5 evidence uses kappa in {0,1}; got %r" % lam)
    near = ROI0 + np.array([dx, dy, 0.0])''')
s=s.replace('''        n_srf = -mat.n
        t_srf = _closest_material_point(P, near) + float(standoff) * n_srf
        t = (1.0 - lam) * t_bed + lam * t_srf
        n = unit((1.0 - lam) * n_bed + lam * n_srf)''','''        n_srf = -mat.n
        t = _closest_material_point(P, near) + float(standoff) * n_srf
        n = n_srf''')
# upright_roll canonical branch for delta=0
s=s.replace('''    u = unit(u); d = np.deg2rad(delta_deg)
    if delta_deg <= 1e-9:
        return 0.0
    ref = np.array([1.0, 0.0, 0.0])''','''    u = unit(u); d = np.deg2rad(delta_deg)
    if delta_deg <= 1e-9:
        # A 0-deg scope's optical axis does not depend on roll.  The canonical
        # horizon-upright branch is roll=0; returning the opposite branch
        # (180 deg) is degenerate and would manufacture a 180-deg horizon flip.
        return 0.0
    ref = np.array([1.0, 0.0, 0.0])''')
s=s.replace('''        # axis(r) = cos(d) u + sin(d)(w cos r + v sin r); choose r so the
        # projected world-up is closest to the resulting image-up.  For a
        # shallow flat-entry scope this is the natural "horizon level" roll.
        b0 = np.cos(d) * u + np.sin(d) * w''','''        # axis(r) = cos(d) u + sin(d)(w cos r + v sin r); choose r so the
        # projected world-up is closest to the resulting image-up.  For a
        # shallow flat-entry scope this is the natural "horizon level" roll.
        # Tie-breaking uses the smallest |r| so the 0/180 twin is not chosen.
        b0 = np.cos(d) * u + np.sin(d) * w''')
s=s.replace('''            if best is None or val > best[0]:
                best = (val, rr)
        return float(best[1])''','''            if best is None or val > best[0] + 1e-12:
                best = (val, rr)
            elif abs(val - best[0]) <= 1e-12 and abs(rr) < abs(best[1]):
                best = (val, rr)
        return float(best[1])''')
p.write_text(s,encoding='utf-8')
print('patched scene_v5')
