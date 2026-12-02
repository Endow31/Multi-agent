from pathlib import Path
p=Path('sim/make_fig_v5_port_kappa.py'); s=p.read_text(encoding='utf-8')
a=s.index('F.tag("firstL"')
b=s.index('F.tag("n_ok"',a)
new='''_fl={}
for _k in K:
    _fl["%.0f"%_k]={}
    for _p in ports:
        _fl["%.0f"%_k][_p]={}
        for _de in [0,30,70]:
            _hit=[r["L"] for r in g["rows"] if r["kappa"]==_k and r["delta"]==_de
                  and r["port"]==_p and r["usable_hard"]]
            _fl["%.0f"%_k][_p]["%.0f"%_de]=(min(_hit) if _hit else None)
F.tag("firstL",_fl)
'''
s=s[:a]+new+s[b:]
p.write_text(s,encoding='utf-8')
print('patched')
