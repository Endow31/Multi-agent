# -*- coding: utf-8 -*-
from pathlib import Path
p = Path("sim/qa_report_v6.py")
t = p.read_text(encoding="utf-8")
t = t.replace("import io, json, os, re, zipfile", "import base64, hashlib, io, json, os, re, zipfile", 1)
t = t.replace("from collections import Counter", "from collections import Counter\nfrom PIL import Image", 1)
old = '''if os.path.exists(DOCX):
    with zipfile.ZipFile(DOCX) as z:
        names = z.namelist()
        media = [n for n in names if n.startswith("word/media/")]
        check("DOCX has 8 images", len(media) == 8, str(len(media)))
        xml = z.read("word/document.xml").decode("utf-8", "replace")
        check("DOCX has no leftover $$", "$$" not in xml)
        check("DOCX has no leftover \\\\frac", "\\\\frac" not in xml)
        check("DOCX has no U+FFFD", "\\ufffd" not in xml)
'''
new = '''if os.path.exists(DOCX):
    with zipfile.ZipFile(DOCX) as z:
        names = z.namelist()
        media = [n for n in names if n.startswith("word/media/")]
        check("DOCX has 8 images", len(media) == 8, str(len(media)))
        xml = z.read("word/document.xml").decode("utf-8", "replace")
        check("DOCX has no leftover $$", "$$" not in xml)
        check("DOCX has no leftover \\\\frac", "\\\\frac" not in xml)
        check("DOCX has no U+FFFD", "\\ufffd" not in xml)

# Every embedded raster must equal the exact PNG currently in figures/.
fig_paths = [os.path.normpath(os.path.join(os.path.dirname(MD), p)) for p in all_imgs]
source_sha = {os.path.basename(p): hashlib.sha256(open(p, "rb").read()).hexdigest()
              for p in fig_paths}
if os.path.exists(HTML):
    html = io.open(HTML, encoding="utf-8").read()
    embedded = [base64.b64decode(x) for x in
                re.findall(r"data:image/png;base64,([A-Za-z0-9+/=]+)", html)]
    embedded_sha = [hashlib.sha256(b).hexdigest() for b in embedded]
    check("HTML embedded images equal current figures",
          sorted(embedded_sha) == sorted(source_sha.values()),
          "%d embedded vs %d source" % (len(embedded_sha), len(source_sha)))
    doc_pngs = set()
    with zipfile.ZipFile(DOCX) as z:
        for n in z.namelist():
            if n.startswith("word/media/"):
                try:
                    doc_pngs.add(hashlib.sha256(z.read(n)).hexdigest())
                except Exception:
                    pass
    check("DOCX embedded images equal current figures",
          sorted(doc_pngs) == sorted(source_sha.values()),
          "%d embedded vs %d source" % (len(doc_pngs), len(source_sha)))
'''
if old not in t:
    raise SystemExit("QA insertion anchor not found")
t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8", newline="\n")
print("qa_report_v6.py updated")
