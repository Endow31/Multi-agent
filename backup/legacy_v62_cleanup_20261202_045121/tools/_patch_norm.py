from pathlib import Path
for f in ("sim/controller_v62.py", "sim/protocol_v62.py", "sim/exp_v62_compare.py",
          "sim/exp_v62_tradeoff.py"):
    p = Path(f)
    s = p.read_text(encoding="utf-8")
    s = s.replace("7-DoF joint QP", "8-DoF joint QP")
    s = s.replace("7-DoF joint constrained QP", "8-DoF joint constrained QP")
    s = s.replace("7-DoF joint policy", "8-DoF joint policy")
    s = s.replace("fast 7-DoF QP", "fast 8-DoF QP")
    p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
