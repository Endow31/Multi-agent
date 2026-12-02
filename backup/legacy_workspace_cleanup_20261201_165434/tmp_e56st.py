from pathlib import Path
import json
p=Path('sim/results/e56_v5_summary.json'); d=json.loads(p.read_text(encoding='utf-8'))
# inspect summary stats structure for roll and closed loop
print(json.dumps(d['roll']['stats'],ensure_ascii=False,indent=1)[:6000])
print('\nCLOSED',json.dumps(d['closed_loop']['kappa1']['modes'],ensure_ascii=False)[:1000])