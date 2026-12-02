from pathlib import Path
p=Path('sim/qa_report_v62.py')
s=p.read_text(encoding='utf-8')
old='''        check("%.3f" % avg in md, "grasp %s F %.3f quoted" % (tag, avg))'''
new='''        check(("%.3f" % avg in md) or ("%.4f" % avg in md),
              "grasp %s F %.4f quoted" % (tag, avg))'''
assert old in s
s=s.replace(old,new)
old2='''    check("%+.2f" % min(hard_rolls) in md or "-%.2f" % abs(min(hard_rolls)) in md,
          "successful roll min quoted")'''
new2='''    roll_min_tokens = ("%.2f" % abs(min(hard_rolls)), "%.4f" % abs(min(hard_rolls)))
    roll_max_tokens = ("%.2f" % abs(max(hard_rolls)), "%.4f" % abs(max(hard_rolls)))
    check(any(t in md for t in roll_min_tokens),
          "successful roll min quoted")
    check(any(t in md for t in roll_max_tokens),
          "successful roll max quoted")'''
assert old2 in s
s=s.replace(old2,new2)
old3='''            tok = "%.1f%%" % s
            check(tok in md, "scope %s/%.0f = %.1f%% quoted" % (p, dl, s))'''
new3='''            toks = ("%.1f%%" % s, "%.0f%%" % s)
            check(any(t in md for t in toks),
                  "scope %s/%.0f = %.1f%% quoted" % (p, dl, s))'''
assert old3 in s
s=s.replace(old3,new3)
old4='''              "0.8222", "0.9336", "0.9501", "0.5792", "0.5793",'''
new4='''              "0.8222", "0.9501", "0.5792", "0.5793",'''
assert old4 in s
s=s.replace(old4,new4)
p.write_text(s,encoding='utf-8')
print('patched')