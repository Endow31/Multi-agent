from pathlib import Path
p=Path('sim/flap_v5.py'); s=p.read_text(encoding='utf-8')
s=s.replace('TY = 34.0','TY = 48.0').replace('TZ = 24.0','TZ = 18.0').replace('TX = 2.0','TX = 4.0')
p.write_text(s,encoding='utf-8')
print('flap params updated')
