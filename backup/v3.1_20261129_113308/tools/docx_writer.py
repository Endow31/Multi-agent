# -*- coding: utf-8 -*-
"""Minimal, dependency-free Markdown -> DOCX writer (subset: headings, paras,
bullets, numbered lists, tables, fenced code, blockquotes, images, bold/italic/code inline)."""
import re, os, zipfile, datetime
from xml.sax.saxutils import escape

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')

def emu(px):  # px at 96 dpi -> EMU
    return int(px * 9525)

class Docx:
    def __init__(self, width_px=640):
        self.body = []
        self.images = []   # list of (rid, filename, bytes, w_px, h_px)
        self.width_px = width_px
        self.nimg = 0

    def _p(self, runs, style=None, align=None, spacing_before=0, spacing_after=120,
           ind_left=0, numid=None):
        ppr = []
        if style: ppr.append(f'<w:pStyle w:val="{style}"/>')
        if align: ppr.append(f'<w:jc w:val="{align}"/>')
        ppr.append(f'<w:spacing w:before="{spacing_before}" w:after="{spacing_after}"/>')
        if ind_left: ppr.append(f'<w:ind w:left="{ind_left}"/>')
        if numid: ppr.append(f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{numid}"/></w:numPr>')
        return f'<w:p><w:pPr>{"".join(ppr)}</w:pPr>{"".join(runs)}</w:p>'

    def add_para(self, text, style=None, align=None, numid=None, size=None, bold=False):
        runs = self.inline(text, size=size, bold=bold)
        self.body.append(self._p(runs, style=style, align=align, numid=numid))

    def inline(self, text, size=None, bold=False, italic=False, mono=False):
        out = []
        # tokenise on **bold**, *italic*, `code`
        pattern = re.compile(r'(\*\*[^*]+\*\*|`[^`]+`|(?<!\*)\*[^*]+\*(?!\*))')
        pos = 0
        for m in pattern.finditer(text):
            if m.start() > pos:
                out.append(self._run(text[pos:m.start()], size, bold, italic, mono))
            tok = m.group(0)
            if tok.startswith('**'):
                out.append(self._run(tok[2:-2], size, True, italic, mono))
            elif tok.startswith('`'):
                out.append(self._run(tok[1:-1], size, bold, italic, True))
            else:
                out.append(self._run(tok[1:-1], size, bold, True, mono))
            pos = m.end()
        if pos < len(text):
            out.append(self._run(text[pos:], size, bold, italic, mono))
        return out or [self._run('', size, bold, italic, mono)]

    def _run(self, text, size, bold, italic, mono):
        if not text:
            return ''
        rpr = []
        if mono:
            rpr.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="Microsoft YaHei"/>')
            rpr.append('<w:shd w:val="clear" w:color="auto" w:fill="F1F3F5"/>')
        else:
            rpr.append('<w:rFonts w:ascii="Microsoft YaHei" w:hAnsi="Microsoft YaHei" w:eastAsia="Microsoft YaHei"/>')
        if bold: rpr.append('<w:b/>')
        if italic: rpr.append('<w:i/>')
        if size: rpr.append(f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>')
        rpr.append('<w:color w:val="1A202C"/>')
        return f'<w:r><w:rPr>{"".join(rpr)}</w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'

    def add_image(self, path, caption=None):
        from struct import unpack
        data = open(path, 'rb').read()
        w, h = png_size(data) if path.lower().endswith('.png') else (1000, 700)
        maxw = self.width_px
        # figures are authored at 200 dpi but PNG pHYs defaults to 72 dpi, so
        # Word would insert them 2.8x too wide and squash them into the text
        # column. Downscale by the physical width so 1 px stays square.
        scale = 72.0 / 200.0
        w, h = int(w * scale), int(h * scale)
        if w > maxw:
            h = int(h * maxw / w); w = maxw
        self.nimg += 1
        rid = f'rId{100+self.nimg}'
        self.images.append((rid, f'image{self.nimg}.png', data, w, h))
        cx, cy = emu(w), emu(h)
        drawing = (
            f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{self.nimg}" name="Picture {self.nimg}"/>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{self.nimg}" name="image{self.nimg}.png"/>'
            f'<pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/>'
            f'<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            f'</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
        self.body.append(f'<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="120" w:after="40"/></w:pPr>{drawing}</w:p>')
        if caption:
            self.body.append(self._p(self.inline(caption, size=18), align='center', spacing_after=160))

    def add_table(self, rows):
        if not rows: return
        ncol = max(len(r) for r in rows)
        grid = ''.join('<w:gridCol w:w="%d"/>' % max(700, int(9000/ncol)) for _ in range(ncol))
        tbl = ['<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>'
               '<w:tblW w:w="5000" w:type="pct"/><w:tblBorders>'
               '<w:top w:val="single" w:sz="4" w:color="D0D7DE"/>'
               '<w:left w:val="single" w:sz="4" w:color="D0D7DE"/>'
               '<w:bottom w:val="single" w:sz="4" w:color="D0D7DE"/>'
               '<w:right w:val="single" w:sz="4" w:color="D0D7DE"/>'
               '<w:insideH w:val="single" w:sz="4" w:color="D0D7DE"/>'
               '<w:insideV w:val="single" w:sz="4" w:color="D0D7DE"/>'
               '</w:tblBorders></w:tblPr><w:tblGrid>' + grid + '</w:tblGrid>']
        for i, row in enumerate(rows):
            cells = []
            for j in range(ncol):
                txt = row[j] if j < len(row) else ''
                shd = '<w:shd w:val="clear" w:color="auto" w:fill="EEF3F8"/>' if i == 0 else ''
                cells.append(f'<w:tc><w:tcPr>{shd}</w:tcPr>'
                             + self._p(self.inline(txt, size=16, bold=(i == 0)), spacing_after=40)
                             + '</w:tc>')
            tbl.append('<w:tr>' + ''.join(cells) + '</w:tr>')
        tbl.append('</w:tbl>')
        self.body.append(''.join(tbl))
        self.body.append(self._p([], spacing_after=120))

    def add_code(self, code):
        for line in code.rstrip('\n').split('\n'):
            runs = [self._run(line if line else ' ', 16, False, False, True)]
            self.body.append(self._p(runs, spacing_after=0, ind_left=120))
        self.body.append(self._p([], spacing_after=120))

    def save(self, path):
        doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               f'<w:document {NS}><w:body>' + ''.join(self.body) +
               '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
               '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" '
               'w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body></w:document>')
        styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          f'<w:styles {NS}>'
          '<w:docDefaults><w:rPrDefault><w:rPr>'
          '<w:rFonts w:ascii="Microsoft YaHei" w:eastAsia="Microsoft YaHei" w:hAnsi="Microsoft YaHei"/>'
          '<w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr></w:rPrDefault></w:docDefaults>'
          '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>'
          '<w:pPr><w:outlineLvl w:val="0"/><w:spacing w:before="360" w:after="160"/></w:pPr>'
          '<w:rPr><w:b/><w:sz w:val="36"/><w:szCs w:val="36"/><w:color w:val="1F3A5F"/></w:rPr></w:style>'
          '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/>'
          '<w:pPr><w:outlineLvl w:val="1"/><w:spacing w:before="280" w:after="120"/></w:pPr>'
          '<w:rPr><w:b/><w:sz w:val="28"/><w:szCs w:val="28"/><w:color w:val="243B53"/></w:rPr></w:style>'
          '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/>'
          '<w:pPr><w:outlineLvl w:val="2"/><w:spacing w:before="220" w:after="100"/></w:pPr>'
          '<w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/><w:color w:val="334E68"/></w:rPr></w:style>'
          '<w:style w:type="paragraph" w:styleId="Quote"><w:name w:val="Quote"/><w:basedOn w:val="Normal"/>'
          '<w:pPr><w:ind w:left="420" w:right="240"/></w:pPr><w:rPr><w:i/><w:color w:val="243B53"/></w:rPr></w:style>'
          '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/></w:style>'
          '</w:styles>')
        numbering = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          f'<w:numbering {NS}>'
          '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/>'
          '<w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="420" w:hanging="240"/></w:pPr></w:lvl></w:abstractNum>'
          '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/>'
          '<w:lvlText w:val="%1."/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="420" w:hanging="240"/></w:pPr></w:lvl></w:abstractNum>'
          '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
          '<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>'
          '</w:numbering>')
        rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>']
        for rid, fn, data, w, h in self.images:
            rels.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{fn}"/>')
        rels.append('</Relationships>')
        ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
              '<Default Extension="xml" ContentType="application/xml"/>'
              '<Default Extension="png" ContentType="image/png"/>'
              '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
              '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
              '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
              '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
              '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
              '</Types>')
        root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
              '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
              '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
              '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
              '</Relationships>')
        now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
        core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
              'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
              'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
              '<dc:title>T-RO 软组织牵拉与持镜多智能体协同暴露研究报告</dc:title>'
              '<dc:creator>Research Report</dc:creator>'
              f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>'
              f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>'
              '</cp:coreProperties>')
        app = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
              '<Application>Codex</Application></Properties>')
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('[Content_Types].xml', ct)
            z.writestr('_rels/.rels', root_rels)
            z.writestr('word/document.xml', doc)
            z.writestr('word/styles.xml', styles)
            z.writestr('word/numbering.xml', numbering)
            z.writestr('word/_rels/document.xml.rels', ''.join(rels))
            z.writestr('docProps/core.xml', core)
            z.writestr('docProps/app.xml', app)
            for rid, fn, data, w, h in self.images:
                z.writestr('word/media/' + fn, data)

def png_size(data):
    from struct import unpack
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        return 1000, 700
    w, h = unpack('>II', data[16:24])
    return w, h

# --- parse markdown ---
def convert(md_path, out_path, width_px=620):
    md = open(md_path, encoding='utf-8').read()
    d = Docx(width_px=width_px)
    lines = md.split('\n')
    i = 0
    in_code = False; code_buf = []
    table_buf = []
    def flush_table():
        nonlocal table_buf
        if not table_buf: return
        rows = []
        for ln in table_buf:
            cells = [c.strip() for c in ln.strip().strip('|').split('|')]
            if all(re.fullmatch(r':?-{2,}:?', c) for c in cells if c):
                continue
            rows.append(cells)
        d.add_table(rows)
        table_buf = []
    while i < len(lines):
        ln = lines[i]
        if ln.strip().startswith('```'):
            if in_code:
                d.add_code('\n'.join(code_buf)); code_buf = []; in_code = False
            else:
                flush_table(); in_code = True
            i += 1; continue
        if in_code:
            code_buf.append(ln); i += 1; continue
        s = ln.rstrip()
        if s.strip().startswith('|') and s.strip().endswith('|'):
            table_buf.append(s); i += 1; continue
        else:
            flush_table()
        if not s.strip():
            i += 1; continue
        if s.startswith('---') and set(s.strip()) <= {'-'}:
            i += 1; continue
        m = re.match(r'^(#{1,6})\s+(.*)$', s)
        if m:
            lvl = len(m.group(1)); txt = m.group(2)
            style = {1:'Heading1',2:'Heading2',3:'Heading3'}.get(lvl,'Heading3')
            size = {1:36,2:28,3:24}.get(lvl,22)
            d.body.append(d._p(d.inline(txt, size=size, bold=True), style=style, spacing_before=260, spacing_after=140))
            i += 1; continue
        m = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)', s)
        if m:
            cap, rel = m.group(1), m.group(2)
            full = os.path.normpath(os.path.join(os.path.dirname(md_path), rel))
            if os.path.exists(full):
                d.add_image(full, caption=cap if not cap.startswith('图') else cap)
            i += 1; continue
        m = re.match(r'^\s*[-*]\s+(.*)$', s)
        if m:
            d.add_para(m.group(1), numid=1); i += 1; continue
        m = re.match(r'^\s*\d+\.\s+(.*)$', s)
        if m:
            d.add_para(m.group(1), numid=2); i += 1; continue
        if s.startswith('>'):
            d.add_para(s.lstrip('> ').strip(), style='Quote'); i += 1; continue
        d.add_para(s)
        i += 1
    flush_table()
    d.save(out_path)
    return d

if __name__ == '__main__':
    doc = convert('report/TRO_report.md', 'report/TRO_report.docx', width_px=620)
    print('docx written, images:', doc.nimg, 'paragraphs:', len(doc.body))
