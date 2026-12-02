import sys  
from pathlib import Path  
p = Path('sim/exp_v6_closed_loop.py')  
s = p.read_text(encoding='utf-8')  
print(len(s))  
