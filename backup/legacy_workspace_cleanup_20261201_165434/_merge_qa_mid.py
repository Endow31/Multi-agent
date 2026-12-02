from pathlib import Path

qa = Path("sim/qa_report_v6.py")
mid = Path("_qa_mid.py")
t = qa.read_text(encoding="utf-8")
m = mid.read_text(encoding="utf-8")

# Turn the helper module into an inline block inside qa_report_v6.py.
body = m.split("def run(check, table_rows, figdata, md, num):", 1)[1]
body = "\n".join(("    " + ln) if ln.strip() else ln for ln in body.splitlines())
inline = ("\ndef _run_v61_mid(check, table_rows, figdata, md, num):\n"
          + body.lstrip("\n") + "\n")

start = t.index("import sys as _sys")
end = t.index("_run_v61_mid(check, table_rows, figdata, md, num)")
end = t.index("\n", end) + 1
t = t[:start] + inline + "\n_run_v61_mid(check, table_rows, figdata, md, num)\n" + t[end:]
qa.write_text(t, encoding="utf-8")
print("merged", len(t))
