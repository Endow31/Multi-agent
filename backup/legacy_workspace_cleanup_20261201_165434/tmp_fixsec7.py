from pathlib import Path
p=Path('tmp_writesec7.py'); t=p.read_text(encoding='utf-8')
t=t.replace('%s','<<<SLOT>>>')
t=t.replace("text = '''## 7.","text = '''## 7.")
t=t.replace("''' % ('\\n'.join(gridlines), '\\n'.join(dxlines), '\\n'.join(inslines), '\\n'.join(rolllines))","'''\ntext=text.replace('<<<SLOT>>>','\\n'.join(gridlines),1)\ntext=text.replace('<<<SLOT>>>','\\n'.join(dxlines),1)\ntext=text.replace('<<<SLOT>>>','\\n'.join(inslines),1)\ntext=text.replace('<<<SLOT>>>','\\n'.join(rolllines),1)")
p.write_text(t,encoding='utf-8')
print('slots',t.count('<<<SLOT>>>'))