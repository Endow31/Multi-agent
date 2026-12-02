from pathlib import Path
p = Path("sim/controller_v62.py")
s = p.read_text(encoding="utf-8")
anchor = '''# ---------------------------------------------------------------- slow layer
def slow_grasp'''
new = '''# ------------------------------------------------------------- event trigger
def should_replan(prev_e, e, stagnated_steps, force_frac=0.97):
    """Event trigger for the slow layer (all thresholds are physical).

    (a) grasp force within `force_frac` of the hard cap;
    (b) exposure stalled (three consecutive steps without cover gain while
        still covered);
    (c) the fast layer has stopped improving in V;
    (d) any hard constraint is violated (clearance, incidence, roll, ...).

    The trigger is evaluated on the TRUE model state returned by the oracle
    check, so it cannot be fooled by a bad linearisation.
    """
    if e is None:
        return "invalid"
    if e["F_r"] >= force_frac * F_MAX:
        return "force"
    if hard_violation(e) > 1e-9:
        return "hard"
    if prev_e is not None and e["cover"] < 0.995:
        if e["cover"] <= prev_e["cover"] + 1e-4 and stagnated_steps >= 2:
            return "stall"
    if prev_e is not None and e["V"] <= prev_e["V"] + 1e-4 and e["V"] < s62.VSTAR:
        return "local_min"
    return ""


def run_joint_events(port, gidx, x0, budget=None, w=None, max_replans=2):
    """Closed-loop joint QP with event-triggered slow-layer re-grasping.

    The initial grasp is the caller's nominal grasp; after a trigger the slow
    layer re-ranks all 42 candidates from the CURRENT tissue state and the
    controller continues from the best new grasp.  Every re-plan is timed and
    the trigger reason is recorded, so the report can show when (and whether)
    the slow layer actually fired.
    """
    t0 = time.perf_counter()
    budget = s62_budget() if budget is None else int(budget)
    x = project(np.asarray(x0, float))
    e = evaluate(port, gidx, x)
    C0 = tip_from_state(port, x)
    Fpeak = e["F_r"]
    steps, replans = 0, 0
    slow_sec, events = 0.0, []
    prev = None
    stagn = 0
    while steps < budget:
        xn, en, tm = qp_step(port, gidx, x, w=w)
        if en is None:
            break
        if en["cover"] < (prev["cover"] if prev is not None else 1.0):
            stagn = 0
        else:
            stagn += 1
        reason = should_replan(prev, en, stagn)
        if reason and replans < max_replans:
            t1 = time.perf_counter()
            rows, _ = slow_grasp(port, topk=1)
            slow_sec += time.perf_counter() - t1
            replans += 1
            if rows:
                g2 = int(rows[0]["g"])
                xs, es = initial_scope(port, g2)
                if xs is not None and hard_violation(es) <= hard_violation(en):
                    gidx, x, en = g2, project(xs), es
                    events.append(dict(step=steps, reason=reason, g=g2,
                                       psi=float(x[0]), V=float(en["V"])))
        if np.allclose(xn, x):
            break
        prev, x, e = e, xn, en
        Fpeak = max(Fpeak, e["F_r"])
        steps += 1
        if e["usable_hard"]:
            break
    row = dict(V=float(e["V"]), hard=bool(e["usable_hard"]),
               cover=float(e["cover"]), ctr=float(e["ctr"]),
               depth=float(e["depth"]),
               theta=(None if e["theta"] is None else float(e["theta"])),
               F_peak=float(Fpeak), eps=float(e["eps_max"]),
               drag=float(e["disp"]), tilt=float(e["tilt"]),
               roll=float(e["roll"]), roll_res=float(e["roll_res"]),
               L_trocar=float(e["L_trocar"]), psi=float(e["psi"]),
               beta=float(e["beta"]), s=float(e["s"]),
               clear_rod=float(e["clearance"]["rod_tissue"]),
               clear_scope=float(e["clearance"]["scope_tissue"]),
               clear_sight=float(e["clearance"]["sight_rod"]),
               steps=int(steps), wall=float(time.perf_counter() - t0),
               replans=int(replans), slow_sec=float(slow_sec),
               events=events, g_final=int(gidx),
               scope_travel=float(np.linalg.norm(np.asarray(e["tip"], float)
                                                 - np.asarray(C0, float))))
    return x, e, row


def s62_budget():
    return 14


# ---------------------------------------------------------------- slow layer
def slow_grasp'''
s = s.replace(anchor, new, 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
