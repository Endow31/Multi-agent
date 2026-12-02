from pathlib import Path
p = Path("sim/scene_v62.py")
s = p.read_text(encoding="utf-8")
# fast_pose: also require the exact pose to be physically usable
s = s.replace('''    for proxy, C, r in cand[:int(topk)]:
        e = evaluate(C, port, delta, r, gidx, psi, rho, lateral, yaw)
        key = (e["V"], e["ctr"], -e["roll_res"], -e["L_trocar"])
        if best is None or key > best[0]:
            best = (key, e)''', '''    for proxy, C, r in cand[:int(topk)]:
        e = evaluate(C, port, delta, r, gidx, psi, rho, lateral, yaw)
        if not e["clearance_ok"]:
            continue
        key = (e["V"], e["ctr"], -e["roll_res"], -e["L_trocar"])
        if best is None or key > best[0]:
            best = (key, e)''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
