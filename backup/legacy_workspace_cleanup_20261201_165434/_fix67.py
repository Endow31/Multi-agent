from pathlib import Path
p=Path('sim/exp_v6_summary.py')
s=p.read_text(encoding='utf-8')
s=s.replace('hard=int(sum(bool((r["reaim"] or {}).get("usable_hard")) for r in rows)),\n        meanV=float(np.mean([(r["reaim"] or {}).get("V", 0.0) for r in rows])))',
            'hard=int(sum(bool(r.get("usable_hard")) for r in rows)),\n        meanV=float(np.mean([r.get("V") if r.get("V") is not None else 0.0 for r in rows])))')
p.write_text(s,encoding='utf-8')
