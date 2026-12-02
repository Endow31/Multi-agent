from pathlib import Path
p=Path('sim/make_fig_v5_success_failure.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''REF=next(r for r in g["rows"] if r["port"]==PORT_NAME and r["delta"]==0.0
         and r["kappa"]==K and r["L"]==24.0)
REF_C=np.array(REF["tip"],float); REF_ROLL=float(REF["roll"])''','''REF=next(r for r in g["rows"] if r["port"]==PORT_NAME and r["delta"]==0.0
         and r["kappa"]==K and r["L"]==32.0 and r["tip"] is not None)
REF_C=np.array(REF["tip"],float); REF_ROLL=float(REF["roll"])
REF_L=32.0''')
s=s.replace('''CASES=[("(a) 固定 0° 镜，L=24",0.0,24.0,"fixed"),
       ("(b) 同一固定 0° 镜，L=32",0.0,32.0,"fixed"),
       ("(c) 同一固定 0° 镜，L=40",0.0,40.0,"fixed"),
       ("(d) L=40，允许 30° 镜重新摆位",30.0,40.0,"reaim")]''','''CASES=[("(a) 固定 0° 镜（在 L=32 选姿）",0.0,32.0,"fixed"),
       ("(b) 同一固定 0° 镜，L=40",0.0,40.0,"fixed"),
       ("(c) 同一固定 0° 镜，L=44",0.0,44.0,"fixed"),
       ("(d) L=40，允许 30° 镜重新摆位",30.0,40.0,"reaim")]''')
p.write_text(s,encoding='utf-8')
print('patched ref')
