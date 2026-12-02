import re
from pathlib import Path
t=Path("report/TRO_report.md").read_text(encoding="utf-8")
for pat in ["v5.1","v5.0","e50","e51","e52","e53","e54","e55","e56","e57","e58","e59","21/40","15/40","9/40","36/36","23/23","45%","锁死","横移镜尖","补角","20.03","25.79","28.66","L=","L^*","o/8","10/40","26/40","22/40","每格 40","/25","每格 25"]:
    hits=[(i,l) for i,l in enumerate(t.splitlines(),1) if pat in l]
    if hits:
        print("PAT",pat,len(hits))
        for i,l in hits[:8]: print("  ",i,l[:240])
