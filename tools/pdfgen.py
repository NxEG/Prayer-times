# -*- coding: utf-8 -*-
"""Generic prayer-site PDF download builder: spec -> HTML -> PDF."""
import json, os, re, subprocess, sys

# The sheet's font ships with the repo. It used to be read from
# /usr/share/fonts/truetype/noto/, a file that belongs to the runner's fonts-noto-core
# package and changes when that package does - so the same spec could paginate differently
# on two machines, and on 30 Dec 2026 one unit came out "not what the spec builds" on the
# runner while a local rebuild was byte-identical. The font is part of the build now.
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
_NASKH = {'__NASKH_400__': 'file://' + os.path.join(FONTS, 'NotoNaskhArabic-Regular.ttf'),
          '__NASKH_700__': 'file://' + os.path.join(FONTS, 'NotoNaskhArabic-Bold.ttf')}

CSS = """
@font-face { font-family:'Naskh'; src:url('__NASKH_400__') format('truetype'); font-weight:400; }
@font-face { font-family:'Naskh'; src:url('__NASKH_700__') format('truetype'); font-weight:700; }
@page { size:A4; margin:16mm 14mm 14mm 14mm; }
* { margin:0; padding:0; box-sizing:border-box; }
body { font-family:'Naskh',serif; color:#241a12; direction:rtl; }
.cover { height:257mm; display:flex; flex-direction:column; justify-content:space-between; text-align:center; page-break-after:always; padding:6mm 0 4mm; }
.cover-top .brand { font-size:14pt; color:#1E5A72; letter-spacing:.5px; }
.cover-mid { padding:0 4mm; }
.cover-bot { padding:0 8mm; }
.cover h1 { font-size:40pt; font-weight:700; color:#14513F; line-height:1.35; }
.cover .sub { font-size:16pt; color:#4a3a2a; margin-top:6mm; }
.cover .rule { width:60mm; height:2.4mm; background:#C9A227; border-radius:2mm; margin:9mm auto; }
.cover .chips { margin-top:6mm; }
.cover .chips span { display:inline-block; border:0.45mm solid #C9A227; border-radius:8mm; padding:1.4mm 6mm; margin:0 2mm; font-size:12pt; color:#14513F; }
.cover .meta { font-size:12pt; color:#6b5a49; line-height:2; margin-top:6mm; }
.cover-list { margin:0 auto; max-width:118mm; text-align:right; }
.cover-list .cl { font-size:12.5pt; color:#33261a; line-height:2.1; padding-right:8mm; position:relative; }
.cover-list .cl:before { content:'◆'; position:absolute; right:0; color:#C9A227; font-size:9pt; }
.cover .warn { font-size:10.5pt; color:#6b5a49; line-height:1.9; margin:0 auto 6mm; max-width:132mm; }
.cover .sig { font-size:11.5pt; color:#1E5A72; border-top:0.4mm solid #e2d9c9; padding-top:4mm; }
.big .card { padding:6.5mm 5mm; margin-bottom:6.5mm; }
.big .dhikr { font-size:16.4pt; line-height:2.15; }
.big .when { font-size:12pt; }
.card { display:flex; gap:3.5mm; border:0.5mm solid #e2d9c9; border-radius:3mm; padding:3.9mm 4.4mm; margin-bottom:4.4mm; page-break-inside:avoid; break-inside:avoid; }
.brk { page-break-before:always; }
/* a bullet must never split: a list item that does not fit moves whole to the next page */
li { page-break-inside:avoid; break-inside:avoid; }
ul, ol { orphans:2; widows:2; }

.note.brk { margin-top:0; }
.tight .card { padding:3.1mm 4mm; margin-bottom:3.1mm; }
.tight .dhikr { font-size:13.3pt; line-height:1.85; }
.tight .ref { font-size:9.2pt; margin-top:1.6mm; padding-top:1.2mm; }
.tight .when { font-size:10.6pt; margin-top:1mm; }
.tight .note { margin-top:3mm; }
.tight .note p, .tight .note li { font-size:9.8pt; line-height:1.58; }
.tight .note .src { font-size:9.2pt; padding:2.4mm; margin-top:2mm; }
.num { flex:0 0 9mm; height:9mm; border-radius:50%; background:#14513F; color:#fff; font-size:11pt; text-align:center; line-height:9mm; font-weight:700; }
.body { flex:1; }
.dhikr { font-size:13.9pt; line-height:1.98; }
.when { font-size:11pt; color:#1E5A72; margin-top:1.4mm; }
.ref { font-size:9.5pt; color:#6b5a49; margin-top:2mm; border-top:0.2mm dashed #d8cdb9; padding-top:1.5mm; }
.note { margin-top:5mm; }
.note h2 { font-size:15.5pt; color:#14513F; margin-bottom:2.5mm; }
.note h3 { font-size:12.5pt; color:#1E5A72; margin:3mm 0 1mm; }
.note p, .note li { font-size:10.4pt; line-height:1.68; color:#33261a; }
.note ul { margin:2mm 5mm 0 0; }
.note .src { margin-top:3mm; font-size:9.6pt; color:#4a3a2a; background:#F8F6E7; border:0.3mm solid #e2d9c9; border-radius:3mm; padding:3mm; }
table.sch { width:100%; border-collapse:collapse; font-size:10.6pt; margin-top:2mm; }
table.sch th, table.sch td { border:0.3mm solid #e2d9c9; padding:1.6mm 2mm; text-align:right; }
table.sch th { background:#F8F6E7; color:#14513F; }
"""
for _k, _v in _NASKH.items():
    CSS = CSS.replace(_k, _v)

def build_html(spec):
    cards = []
    for it in spec['items']:
        brk = ' brk' if it.get('brk') else ''
        when = '<div class="when">%s</div>' % it['when'] if it.get('when') else ''
        cards.append('<section class="card%s"><div class="num">%d</div><div class="body"><p class="dhikr">%s</p>%s'
                     '<p class="ref">%s</p></div></section>' % (brk, it['n'], it['text'], when, it['ref']))
    extra = ''
    for sec in spec.get('sections', []):
        body = ''
        if sec.get('p'):
            body += '<p>%s</p>' % sec['p']
        for h, p in sec.get('pairs', []):
            body += '<h3>%s</h3><p>%s</p>' % (h, p)
        if sec.get('ul'):
            body += '<ul>' + ''.join('<li>%s</li>' % x for x in sec['ul']) + '</ul>'
        if sec.get('table'):
            t = sec['table']
            body += '<table class="sch"><thead><tr>' + ''.join('<th>%s</th>' % h for h in t['head']) + '</tr></thead><tbody>'
            body += ''.join('<tr>' + ''.join('<td>%s</td>' % c for c in row) + '</tr>' for row in t['rows'])
            body += '</tbody></table>'
        extra += '<div class="note%s"><h2>%s</h2>%s</div>' % (' brk' if sec.get('brk') else '', sec['h'], body)
    src = '<div class="note"><h2>المصدر والمنهج</h2><p>%s</p><ul>%s</ul><div class="src">%s</div></div>' % (
        spec['method_p'], ''.join('<li>%s</li>' % x for x in spec['method_ul']), spec['src_box'])
    chips = ''.join('<span>%s</span>' % c for c in spec['chips'])
    lst = ''.join('<div class="cl">%s</div>' % x for x in spec['cover_list'])
    return """<!doctype html>
<html dir="rtl" lang="ar"><head><meta charset="utf-8"><title>%s</title><style>%s%s</style></head><body class="%s">
<div class="cover">
  <div class="cover-top"><div class="brand">مواقيت الصلاة · <span dir="ltr">prayertimessaudi.com</span></div></div>
  <div class="cover-mid">
    <h1>%s</h1>
    <div class="rule"></div>
    <div class="sub">%s</div>
    <div class="chips">%s</div>
    <div class="meta">%s</div>
  </div>
  <div class="cover-list">%s</div>
  <div class="cover-bot">
    <p class="warn">%s</p>
    <p class="sig">مواقيت الصلاة · <span dir="ltr">prayertimessaudi.com</span></p>
  </div>
</div>
%s
%s
</body></html>""" % (spec.get('pdf_title') or ('%s — مواقيت الصلاة' % spec['cover_title']),
                     CSS, spec.get('css_extra',''), ' '.join(k for k in ('big','tight') if spec.get(k)), spec['cover_title'], spec['cover_sub'], chips, spec['cover_meta'], lst,
                     spec['warn'], '\n'.join(cards), extra + src)

def make(spec):
    html = build_html(spec)
    import os
    work = os.environ.get('PRAYER_WORK') or '/tmp'
    os.makedirs(work, exist_ok=True)
    hp = os.path.join(work, '%s.html' % spec['slug'])
    open(hp, 'w', encoding='utf-8').write(html)
    pdf = os.path.join(work, '%s.pdf' % spec['slug'])
    subprocess.run(['google-chrome','--headless','--disable-gpu','--no-sandbox','--no-pdf-header-footer',
                    '--print-to-pdf='+pdf,'file://'+hp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Chrome stamps the build clock into the sheet: two builds of the same input differed by
    # exactly four bytes, so every rebuild left 35 "changed" PDFs in git status and the noise
    # hid the change someone was looking for. The stamp is not content. It is replaced in
    # place, same length, so the file's own offsets stay valid and a rebuild produces the
    # same bytes.
    data = open(pdf, 'rb').read()
    fixed = re.sub(rb"D:\d{14}[+\-]\d{2}'\d{2}'", b"D:20000101000000+00'00'", data)
    if fixed != data:
        open(pdf, 'wb').write(fixed)
    return pdf

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1], encoding='utf-8'))
    print(make(spec))
