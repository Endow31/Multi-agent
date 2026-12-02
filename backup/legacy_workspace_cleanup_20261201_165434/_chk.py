import json  
from pathlib import Path  
p=Path('sim/results')  
for n in ['e60_v6_grid.json','e61_v6_pure_retraction.json','e62_v6_active_switch.json','e63_v6_insertion_roll.json','e65_v6_timing.json']:  
    d=json.load(open(p/n,encoding='utf-8'));print(n,d.keys());print('size',Path(p/n).stat().st_size)  
import json  
for n in ['e60_v6_grid.json','e61_v6_pure_retraction.json','e62_v6_active_switch.json','e63_v6_insertion_roll.json','e65_v6_timing.json']:  
    d=json.load(open(p/n,encoding='utf-8'));print('===',n);print(json.dumps(d if n.startswith('e65') else {k:v for k,v in d.items() if k!='rows'},ensure_ascii=False)[:1200])  
