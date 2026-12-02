from pathlib import Path
import re
for name in ['make_fig_v5_scene.py','make_fig_v5_success_failure.py','make_fig_v5_port_kappa.py','make_fig_v5_roll.py','make_fig_v5_insertion.py','make_fig_v5_closed_loop.py','make_fig_v5_dx.py']:
 t=(Path('sim')/name).read_text(encoding='utf-8')
 print('\n====',name,'====')
 for i,l in enumerate(t.splitlines(),1):
  if any(k in l for k in ['TITLE','SUPTITLE','suptitle','set_title','F.tag','F.emit','savefig','xlabel','ylabel','yscale','axvline','axhline','text(']):
   print(f'{i}: {l[:250]}')