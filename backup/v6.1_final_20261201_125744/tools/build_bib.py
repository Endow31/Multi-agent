import json, io, os
cat = json.load(open('reference/catalog.json', encoding='utf-8'))
def esc(s):
    if s is None: return ''
    return (str(s).replace('\\','\\textbackslash{}').replace('&','\\&').replace('%','\\%')
            .replace('$','\\$').replace('#','\\#').replace('_','\\_')
            .replace('{','\\{').replace('}','\\}').replace('~','\\textasciitilde{}')
            .replace('^','\\textasciicircum{}'))
def typ(c):
    t = (c.get('type') or '').lower()
    if 'proceedings' in t or 'conference' in t: return 'inproceedings'
    if 'book' in t: return 'book'
    return 'article'
out=[]
for c in cat:
    t = typ(c)
    out.append('@%s{%s,' % (t, c['key']))
    out.append('  title = {%s},' % esc(c.get('title')))
    out.append('  author = {%s},' % ' and '.join(c.get('authors') or []))
    if t=='inproceedings':
        out.append('  booktitle = {%s},' % esc(c.get('venue')))
    else:
        out.append('  journal = {%s},' % esc(c.get('venue')))
    out.append('  year = {%s},' % c.get('year'))
    if c.get('volume'): out.append('  volume = {%s},' % c['volume'])
    if c.get('issue'): out.append('  number = {%s},' % c['issue'])
    if c.get('pages'): out.append('  pages = {%s},' % str(c['pages']).replace('–','--'))
    if c.get('doi'): out.append('  doi = {%s},' % c['doi'])
    if c.get('url'): out.append('  url = {%s},' % c['url'])
    if c.get('pdf'): out.append('  note = {PDF: %s},' % esc(c['pdf']))
    out.append('}\n')
io.open('reference/references.bib','w',encoding='utf-8',newline='\n').write('\n'.join(out))
print('bib entries', len(cat))
