from pathlib import Path
p=Path('sim/make_fig_v5_roll.py'); t=p.read_text(encoding='utf-8')
t=t.replace('''F.tag("modes",{("%.0f"%de):{tag:{"n":sum(1 for r in rows if r["delta"]==de and r[tag]),''','''F.tag("modes",{("%.0f"%de):{tag:{"n":sum(1 for r in rows if r["delta"]==de and r[tag]),
                                "hard":sum(1 for r in rows if r["delta"]==de and r[tag] and r[tag]["hard"]),''')
p.write_text(t,encoding='utf-8')
print('tag now has hard counts')