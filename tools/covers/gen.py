import os as _os
_PRAYER = _os.environ.get('PRAYER_REPO') or '/tmp/sites/prayer'
_SEOCRAFT = _os.environ.get('SEOCRAFT_REPO') or '/tmp/sites/seocraft'
_HERE = _os.path.dirname(_os.path.abspath(__file__))
import json, os, subprocess, sys

PRAYER_HTML = """<!doctype html><html dir="rtl" lang="ar"><head><meta charset="utf-8">
<style>
@font-face {{ font-family:'PTB'; src:url('file://__PRAYER__/assets/noto-ar-bold.woff') format('woff'); }}
@font-face {{ font-family:'PTR'; src:url('file://__PRAYER__/assets/noto-ar-regular.woff') format('woff'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:1200px; height:630px; overflow:hidden; background:#F8F6E7; font-family:'PTB',sans-serif; }}
.pattern {{ position:absolute; inset:0; opacity:.32; }}
.arch {{ position:absolute; left:44px; top:36px; width:462px; height:492px; background:#1E5A72;
  border:3px solid #C9A227; border-radius:231px 231px 26px 26px; overflow:hidden; }}
.badge {{ position:absolute; right:44px; top:34px; background:#1E5A72; color:#FBF4E6; font-family:'PTB';
  font-size:23px; padding:11px 26px; border-radius:999px; }}
.h1 {{ position:absolute; right:44px; top:104px; width:660px; text-align:right; color:#4A2B12;
  font-family:'PTB'; font-size:52px; line-height:1.42; }}
.gold {{ position:absolute; right:44px; top:296px; width:104px; height:6px; background:#C9A227; border-radius:3px; }}
.sub {{ position:absolute; right:44px; top:330px; width:640px; text-align:right; color:#2F6E86;
  font-family:'PTR'; font-size:29px; line-height:1.6; }}
.bar {{ position:absolute; left:0; right:0; bottom:0; height:62px; background:#14513F; }}
.bar img {{ position:absolute; right:36px; top:14px; height:34px; }}
.bar .url {{ position:absolute; left:36px; top:19px; color:#CFE3D6; font-family:'PTR'; font-size:21px; direction:ltr; }}
.ill {{ position:absolute; left:0; top:0; width:100%; height:100%; }}
.cap {{ position:absolute; color:#EAF3F5; font-family:'PTR'; font-size:19px; }}
</style></head><body>
{pattern}
<div class="arch">{ill}<div class="cap" style="right:26px;top:210px">{cap1}</div><div class="cap" style="left:26px;top:414px">{cap2}</div></div>
<div class="badge">{badge}</div>
<div class="h1">{title}</div>
<div class="gold"></div>
<div class="sub">{sub}</div>
<div class="bar"><img src="file://__PRAYER__/assets/brand-lockup-dark.svg"><div class="url">prayertimessaudi.com</div></div>
</body></html>"""

SEO_HTML = """<!doctype html><html dir="rtl" lang="ar"><head><meta charset="utf-8">
<style>
@font-face {{ font-family:'SB'; src:url('file://__SEOCRAFT__/assets/noto-ar-bold.woff') format('woff'); }}
@font-face {{ font-family:'SR'; src:url('file://__SEOCRAFT__/assets/noto-ar-regular.woff') format('woff'); }}
@font-face {{ font-family:'IL'; src:url('file://__SEOCRAFT__/assets/inter-latin.woff2') format('woff2'); }}
.lat {{ font-family:'DejaVu Sans',sans-serif !important; direction:ltr; unicode-bidi:isolate; }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:1200px; height:630px; overflow:hidden; background:linear-gradient(105deg,#3A42D5 0%,#5E49F0 100%);
  font-family:'SB',sans-serif; }}
.badge {{ position:absolute; right:44px; top:38px; border:2px solid rgba(255,255,255,.75); color:#FFF;
  font-size:23px; padding:10px 26px; border-radius:999px; }}
.h1 {{ position:absolute; right:44px; top:112px; width:680px; text-align:right; color:#FFF; font-size:54px; line-height:1.38; }}
.sub {{ position:absolute; right:44px; top:330px; width:640px; text-align:right; color:#FFE9A8; font-family:'SR'; font-size:28px; line-height:1.6; }}
.ill {{ position:absolute; left:52px; top:96px; width:400px; height:340px; }}
.card {{ position:absolute; left:44px; bottom:36px; background:#FFF; border-radius:16px; padding:14px 26px;
  display:flex; align-items:center; gap:12px; box-shadow:0 8px 24px rgba(20,20,80,.25); }}
.card .nm {{ color:#1B2559; font-family:'SB'; font-size:30px; direction:ltr; }}
</style></head><body>
<div class="badge">{badge}</div>
<div class="h1">{title}</div>
<div class="sub">{sub}</div>
<div class="ill">{ill}</div>
<div class="card"><img src="file://__SEOCRAFT__/logo.png" style="height:40px"><span class="nm">SeoCraft</span></div>
</body></html>"""

def star_pattern():
    import math
    pts=[]
    for k in range(16):
        r = 54 if k%2==0 else 20
        a = math.radians(k*22.5)
        pts.append('%.1f %.1f' % (60+r*math.sin(a), 56-r*math.cos(a)))
    star = '<polygon points="%s" fill="none" stroke="#DCD3B4" stroke-width="2"/>' % ' '.join(pts)
    cells = []
    for y in range(0, 640, 108):
        for x in range(0, 1210, 108):
            cells.append('<g transform="translate(%d,%d)">%s</g>' % (x, y, star))
    return ('<svg class="pattern" xmlns="http://www.w3.org/2000/svg" width="1200" height="630">'
            + ''.join(cells) + '</svg>')

ILLS = {
 'mountain': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">
   <line x1="30" y1="392" x2="432" y2="392" stroke="#EAF3F5" stroke-width="3" stroke-dasharray="9 9" opacity=".7"/>
   <path d="M30 392 L150 250 L232 330 L300 236 L432 392" fill="none" stroke="#EAF3F5" stroke-width="5" stroke-linejoin="round"/>
   <circle cx="352" cy="196" r="34" fill="none" stroke="#C9A227" stroke-width="5"/>
   <path d="M352 152 v-18 M352 240 v18 M308 196 h-18 M396 196 h18" stroke="#C9A227" stroke-width="4" stroke-linecap="round"/>
   <circle cx="150" cy="250" r="7" fill="#C9A227"/>
   <path d="M96 392 a54 54 0 0 1 108 0" fill="none" stroke="#C9A227" stroke-width="4" opacity=".9"/>
   <text x="231" y="452" text-anchor="middle" fill="#EAF3F5" font-size="21" font-family="PTR">أفق المدينة على ارتفاع ٢٢٧٠ مترًا</text>
 </svg>""",
 'window': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">
   <line x1="40" y1="380" x2="422" y2="380" stroke="#EAF3F5" stroke-width="3"/>
   <path d="M60 380 a171 171 0 0 1 342 0" fill="none" stroke="#EAF3F5" stroke-width="3" stroke-dasharray="8 10" opacity=".65"/>
   <circle cx="112" cy="380" r="11" fill="#EAF3F5"/>
   <circle cx="350" cy="380" r="11" fill="#C9A227"/>
   <path d="M112 380 a171 171 0 0 1 238 0" fill="none" stroke="#C9A227" stroke-width="5"/>
   <text x="112" y="424" text-anchor="middle" fill="#EAF3F5" font-size="20" font-family="PTR">الفجر</text>
   <text x="350" y="424" text-anchor="middle" fill="#C9A227" font-size="20" font-family="PTR">الشروق</text>
   <text x="231" y="300" text-anchor="middle" fill="#EAF3F5" font-size="30" font-family="PTB">٨٣ دقيقة</text>
 </svg>""",
 'shadow': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">
   <line x1="40" y1="400" x2="422" y2="400" stroke="#EAF3F5" stroke-width="3"/>
   <rect x="196" y="196" width="16" height="204" rx="6" fill="#EAF3F5"/>
   <path d="M212 400 L372 400 L212 300 Z" fill="#C9A227" opacity=".85"/>
   <circle cx="104" cy="150" r="30" fill="none" stroke="#C9A227" stroke-width="5"/>
   <path d="M104 106 v-16 M104 210 v-6 M60 150 h-16 M148 150 h16" stroke="#C9A227" stroke-width="4" stroke-linecap="round"/>
   <text x="292" y="452" text-anchor="middle" fill="#EAF3F5" font-size="20" font-family="PTR">ظل الشيء مثله</text>
 </svg>""",
 'table': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 400">
   <rect x="20" y="40" width="380" height="60" rx="16" fill="none" stroke="#FFF" stroke-width="4"/>
   <rect x="20" y="120" width="380" height="60" rx="16" fill="none" stroke="#FFF" stroke-width="4"/>
   <rect x="20" y="200" width="380" height="60" rx="16" fill="none" stroke="#FFF" stroke-width="4"/>
   <rect x="20" y="280" width="380" height="60" rx="16" fill="none" stroke="#FFF" stroke-width="4"/>
   <circle cx="356" cy="70" r="12" fill="#FFE9A8"/><circle cx="356" cy="150" r="12" fill="#7BE3B0"/>
   <circle cx="356" cy="230" r="12" fill="#7BE3B0"/><circle cx="356" cy="310" r="12" fill="#FFE9A8"/>
   <path d="M70 70 h180 M70 150 h140 M70 230 h200 M70 310 h120" stroke="#FFF" stroke-width="8" stroke-linecap="round" opacity=".85"/>
 </svg>""",
 'shield': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 400">
   <path d="M210 30 L360 90 v120 c0 90 -60 145 -150 170 -90 -25 -150 -80 -150 -170 V90 Z" fill="none" stroke="#FFF" stroke-width="6"/>
   <path d="M150 150 l60 70 -40 20 60 70" fill="none" stroke="#FFE9A8" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
   <circle cx="210" cy="120" r="9" fill="#FFE9A8"/>
 </svg>""",
 'clock': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">
   <circle cx="231" cy="238" r="152" fill="none" stroke="#EAF3F5" stroke-width="4" opacity=".85"/>
   <path d="M231 86 A152 152 0 0 1 362 170" fill="none" stroke="#C9A227" stroke-width="12" stroke-linecap="round"/>
   <path d="M362 170 A152 152 0 0 1 293 372" fill="none" stroke="#EAF3F5" stroke-width="12" stroke-linecap="round" opacity=".9"/>
   <path d="M293 372 A152 152 0 0 1 122 296" fill="none" stroke="#C9A227" stroke-width="12" stroke-linecap="round" opacity=".6"/>
   <path d="M122 296 A152 152 0 0 1 231 86" fill="none" stroke="#EAF3F5" stroke-width="12" stroke-linecap="round" opacity=".45"/>
   <circle cx="231" cy="238" r="9" fill="#EAF3F5"/>
   <path d="M231 238 L231 140" stroke="#EAF3F5" stroke-width="5" stroke-linecap="round"/>
   <path d="M231 238 L300 268" stroke="#C9A227" stroke-width="5" stroke-linecap="round"/>
   <text x="231" y="452" text-anchor="middle" fill="#EAF3F5" font-size="21" font-family="PTR">الفواصل بين الصلوات الخمس</text>
 </svg>""",
 'solstice': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">
   <line x1="40" y1="372" x2="422" y2="372" stroke="#EAF3F5" stroke-width="3"/>
   <path d="M60 372 a171 171 0 0 1 342 0" fill="none" stroke="#EAF3F5" stroke-width="3" stroke-dasharray="8 10" opacity=".45"/>
   <path d="M128 372 a103 103 0 0 1 206 0" fill="none" stroke="#C9A227" stroke-width="5"/>
   <circle cx="231" cy="272" r="26" fill="none" stroke="#C9A227" stroke-width="5"/>
   <circle cx="231" cy="272" r="9" fill="#C9A227"/>
   <text x="231" y="424" text-anchor="middle" fill="#EAF3F5" font-size="21" font-family="PTR">21 ديسمبر: أقصر قوس للشمس</text>
   <text x="231" y="196" text-anchor="middle" fill="#EAF3F5" font-size="24" font-family="PTB">فرق النهار: 3 ساعات و4 دقائق</text>
 </svg>""",
 'map': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">
   <path d="M60 340 C 140 250, 240 300, 300 220 S 380 160, 410 190" fill="none" stroke="#EAF3F5" stroke-width="3" stroke-dasharray="10 10" opacity=".5"/>
   <line x1="120" y1="120" x2="120" y2="400" stroke="#EAF3F5" stroke-width="2" stroke-dasharray="5 9" opacity=".35"/>
   <line x1="330" y1="120" x2="330" y2="400" stroke="#EAF3F5" stroke-width="2" stroke-dasharray="5 9" opacity=".35"/>
   <path d="M150 360 a34 34 0 1 1 68 0 c0 26 -34 54 -34 54 s-34 -28 -34 -54 z" fill="none" stroke="#EAF3F5" stroke-width="5"/>
   <circle cx="184" cy="358" r="11" fill="#EAF3F5"/>
   <path d="M290 250 a34 34 0 1 1 68 0 c0 26 -34 54 -34 54 s-34 -28 -34 -54 z" fill="none" stroke="#C9A227" stroke-width="5"/>
   <circle cx="324" cy="248" r="11" fill="#C9A227"/>
   <text x="231" y="452" text-anchor="middle" fill="#EAF3F5" font-size="21" font-family="PTR">مدينتان، وخط طول بينهما</text>
 </svg>""",
 'blocks': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 400">
   <path d="M70 90 q-22 0 -22 26 v40 q0 24 -18 24 q18 0 18 24 v40 q0 26 22 26" fill="none" stroke="#FFF" stroke-width="5" opacity=".75"/>
   <path d="M350 90 q22 0 22 26 v40 q0 24 18 24 q-18 0 -18 24 v40 q0 26 -22 26" fill="none" stroke="#FFF" stroke-width="5" opacity=".75"/>
   <rect x="96" y="96" width="228" height="56" rx="14" fill="none" stroke="#FFF" stroke-width="4"/>
   <rect x="96" y="172" width="228" height="56" rx="14" fill="none" stroke="#FFE9A8" stroke-width="4"/>
   <rect x="96" y="248" width="228" height="56" rx="14" fill="none" stroke="#FFF" stroke-width="4"/>
   <path d="M126 124 h108 M126 200 h140 M126 276 h90" stroke="#FFF" stroke-width="7" stroke-linecap="round" opacity=".85"/>
   <circle cx="298" cy="124" r="7" fill="#7BE3B0"/><circle cx="298" cy="200" r="7" fill="#FFE9A8"/><circle cx="298" cy="276" r="7" fill="#7BE3B0"/>
 </svg>""",
 'refresh': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 400">
   <rect x="150" y="96" width="126" height="168" rx="14" fill="none" stroke="#FFF" stroke-width="5"/>
   <path d="M176 136 h74 M176 166 h74 M176 196 h52" stroke="#FFF" stroke-width="7" stroke-linecap="round" opacity=".8"/>
   <path d="M90 136 A128 128 0 0 1 330 136" fill="none" stroke="#FFE9A8" stroke-width="7" stroke-linecap="round"/>
   <path d="M337.5 156.7 L317.8 140.4 L342.2 131.6 Z" fill="#FFE9A8"/>
   <path d="M330 224 A128 128 0 0 1 90 224" fill="none" stroke="#FFF" stroke-width="5" stroke-linecap="round" opacity=".55"/>
 </svg>""",
 'drift': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">
   <line x1="40" y1="392" x2="422" y2="392" stroke="#EAF3F5" stroke-width="3"/>
   <path d="M70 392 a161 161 0 0 1 322 0" fill="none" stroke="#EAF3F5" stroke-width="3" stroke-dasharray="8 10" opacity=".45"/>
   <path d="M110 392 a121 121 0 0 1 242 0" fill="none" stroke="#C9A227" stroke-width="6"/>
   <circle cx="352" cy="272" r="12" fill="#EAF3F5" opacity=".75"/>
   <circle cx="231" cy="271" r="14" fill="#C9A227"/>
   <path d="M231 320 v40" stroke="#C9A227" stroke-width="4" stroke-dasharray="6 7"/>
   <text x="231" y="452" text-anchor="middle" fill="#EAF3F5" font-size="21" font-family="PTR">قوس اليوم يتغيّر بمقدار دقائق</text>
 </svg>""",
 'hourglass': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">
   <path d="M156 116 h150 M156 396 h150" stroke="#EAF3F5" stroke-width="6" stroke-linecap="round"/>
   <path d="M166 122 h130 l-65 108 z" fill="none" stroke="#EAF3F5" stroke-width="5"/>
   <path d="M166 390 h130 l-65 -108 z" fill="none" stroke="#EAF3F5" stroke-width="5"/>
   <path d="M198 300 l33 60 33 -60 z" fill="#C9A227"/>
   <path d="M231 232 v52" stroke="#C9A227" stroke-width="4" stroke-dasharray="6 8"/>
   <text x="118" y="240" text-anchor="middle" fill="#C9A227" font-size="24" font-family="PTB">90</text>
   <text x="348" y="240" text-anchor="middle" fill="#EAF3F5" font-size="24" font-family="PTB">120</text>
   <text x="231" y="452" text-anchor="middle" fill="#EAF3F5" font-size="21" font-family="PTR">الفاصل بعد المغرب</text>
 </svg>""",
 'globe': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">
   <circle cx="231" cy="246" r="132" fill="none" stroke="#EAF3F5" stroke-width="4"/>
   <ellipse cx="231" cy="246" rx="58" ry="132" fill="none" stroke="#EAF3F5" stroke-width="3" opacity=".6"/>
   <line x1="99" y1="246" x2="363" y2="246" stroke="#EAF3F5" stroke-width="3" opacity=".6"/>
   <path d="M120 190 a140 140 0 0 1 222 0" fill="none" stroke="#EAF3F5" stroke-width="3" opacity=".35"/>
   <circle cx="286" cy="206" r="13" fill="#C9A227"/>
   <path d="M286 206 a132 132 0 0 1 60 96" fill="none" stroke="#C9A227" stroke-width="4" stroke-dasharray="7 8"/>
   <text x="231" y="452" text-anchor="middle" fill="#EAF3F5" font-size="21" font-family="PTR">الساعة تتغيّر، والشمس لا</text>
 </svg>""",
 'citygrid': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 400">
   <rect x="30" y="60" width="360" height="280" rx="20" fill="none" stroke="#FFF" stroke-width="5"/>
   <path d="M150 60 v280 M270 60 v280 M30 150 h360 M30 250 h360" stroke="#FFF" stroke-width="3" opacity=".45"/>
   <circle cx="90" cy="105" r="11" fill="#FFE9A8"/>
   <circle cx="210" cy="105" r="11" fill="#FFF"/>
   <circle cx="330" cy="200" r="11" fill="#FFE9A8"/>
   <circle cx="210" cy="305" r="11" fill="#FFF"/>
   <path d="M90 105 L210 200 L330 200" fill="none" stroke="#FFE9A8" stroke-width="4" stroke-dasharray="8 8"/>
 </svg>""",
 'photoframe': """<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 400">
   <rect x="56" y="76" width="308" height="220" rx="18" fill="none" stroke="#FFF" stroke-width="5"/>
   <circle cx="140" cy="146" r="20" fill="none" stroke="#FFE9A8" stroke-width="5"/>
   <path d="M76 268 L166 186 L226 244 L286 190 L344 268" fill="none" stroke="#FFF" stroke-width="5" stroke-linejoin="round"/>
   <path d="M300 330 h64" stroke="#FFE9A8" stroke-width="6" stroke-linecap="round"/>
   <path d="M338 316 l22 14 -22 14" fill="none" stroke="#FFE9A8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
 </svg>""",
}

def build(spec):
    if spec['site'] == 'prayer':
        html = PRAYER_HTML.format(pattern=star_pattern(), ill=ILLS[spec['ill']], badge=spec['badge'],
                                  title=spec['title'], sub=spec['sub'],
                                  cap1=spec.get('cap1',''), cap2=spec.get('cap2',''))
    else:
        html = SEO_HTML.format(ill=ILLS[spec['ill']], badge=spec['badge'], title=spec['title'], sub=spec['sub'])
    html = html.replace('__PRAYER__', _PRAYER).replace('__SEOCRAFT__', _SEOCRAFT)
    p = _os.path.join(_HERE, '%s.html' % spec['name'])
    open(p, 'w', encoding='utf8').write(html)
    return p

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    for s in spec:
        print(build(s))
