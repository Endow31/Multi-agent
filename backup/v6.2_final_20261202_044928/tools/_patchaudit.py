from pathlib import Path
p=Path('tools/_audit_v62.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace("p.read_text(encoding='utf-8')", "p.read_text(encoding='utf-8-sig')")
p.write_text(s, encoding='utf-8')
print('patched', s.count("utf-8-sig"))