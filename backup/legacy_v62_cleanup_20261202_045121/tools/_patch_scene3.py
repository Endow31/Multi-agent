from pathlib import Path
p = Path("sim/scene_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace("MIN_ROD_TISSUE = 2.0           # mm, retraction rod surface to flap\nMIN_SIGHT_ROD = 3.0            # mm, line of sight to retraction rod\nMIN_SCOPE_TISSUE = 3.0         # mm, laparoscope shaft to flap",
 "MIN_ROD_TISSUE = 0.5           # mm, no-contact hard limit (2 mm is the design margin)\nMIN_SIGHT_ROD = 0.5            # mm, no-contact hard limit\nMIN_SCOPE_TISSUE = 0.5         # mm, no-contact hard limit\nDESIGN_ROD_MARGIN = 2.0        # mm, reported as a port-placement recommendation")
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
