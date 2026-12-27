import re
# -*- coding: utf-8 -*-
import re, os, sys
REPO=os.environ.get('PRAYER_REPO') or os.getcwd()
TODAY='2026-12-20'
TPL='blog/times-differ-between-apps.html'

def build_page(slug, title, desc, body, cover_name, cover_alt, faq, keywords):
    os.chdir(REPO)
    URL='https://prayertimessaudi.com/blog/%s.html' % slug
    t=open(TPL,encoding='utf-8').read()
    head=t[:t.index('</head>')]
    head=re.sub(r'<script type="application/ld\+json">.*?</script>','',head,flags=re.S)
    head=re.sub(r'<title>.*?</title>','<title>%s</title>'%title,head,flags=re.S)
    head=re.sub(r'<meta name="description" content="[^"]*">','<meta name="description" content="%s">'%desc,head)
    head=re.sub(r'<link rel="canonical" href="[^"]*">','<link rel="canonical" href="%s">'%URL,head)
    head=head.replace('https://prayertimessaudi.com/blog/times-differ-between-apps.html',URL)
    head=head.replace('/blog/images/cover-times-differ.jpg','/blog/images/%s'%cover_name)
    head=re.sub(r'(<meta property="og:title" content=")[^"]*(")',r'\g<1>%s\g<2>'%title,head)
    head=re.sub(r'(<meta name="twitter:title" content=")[^"]*(")',r'\g<1>%s\g<2>'%title,head)
    head=re.sub(r'(<meta property="og:description" content=")[^"]*(")',r'\g<1>%s\g<2>'%desc,head)
    head=re.sub(r'(<meta name="twitter:description" content=")[^"]*(")',r'\g<1>%s\g<2>'%desc,head)
    head=re.sub(r'(<meta property="og:image:alt" content=")[^"]*(")',r'\g<1>%s\g<2>'%cover_alt,head)
    head=re.sub(r'(<meta name="twitter:image:alt" content=")[^"]*(")',r'\g<1>%s\g<2>'%cover_alt,head)
    head=head.replace('<style>main>article{max-width:760px;margin-inline:auto}</style>',
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'article.css'),encoding='utf-8').read())
    import json as _json
    def _txt(t):
        # structured data carries text, not markup: a tag with a quote in it
        # breaks the JSON block (two pages shipped broken that way)
        return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', t)).strip()
    ld_a=_json.dumps({"@context":"https://schema.org","@type":"Article","@id":URL+"#article",
        "headline":_txt(title),"mainEntityOfPage":URL,"inLanguage":"ar",
        "datePublished":"2026-12-10","dateModified":"2026-12-10",
        "image":"https://prayertimessaudi.com/blog/images/"+cover_name,
        "author":{"@id":"https://prayertimessaudi.com/#org"},
        "publisher":{"@id":"https://prayertimessaudi.com/#org"},"description":_txt(desc),"keywords":keywords}, ensure_ascii=False)
    ld_b=_json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","@id":URL+"#breadcrumb",
        "itemListElement":[{"@type":"ListItem","position":1,"name":"الرئيسية","item":"https://prayertimessaudi.com/"},
        {"@type":"ListItem","position":2,"name":"المدونة","item":"https://prayertimessaudi.com/blog.html"},
        {"@type":"ListItem","position":3,"name":_txt(re.sub(r'<[^>]+>','',title).split(':')[0]),"item":URL}]}, ensure_ascii=False)
    ld_f=_json.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[
        {"@type":"Question","name":_txt(q[0]),"acceptedAnswer":{"@type":"Answer","text":_txt(q[1])}} for q in faq]}, ensure_ascii=False)
    head+='<script type="application/ld+json">%s</script>\n<script type="application/ld+json">%s</script>\n<script type="application/ld+json">%s</script>\n</head>'%(ld_a,ld_b,ld_f)
    tail=t[t.index('</main>'):]
    page=head+'\n<body>'+t[t.index('<svg width="0"'):t.index('<main id="main">')]+'<main id="main">\n'+body+tail
    open('blog/%s.html'%slug,'w',encoding='utf-8').write(page)
    return URL

def add_card(slug, thumb, alt, h2, p, date='2026-12-10'):
    """Add an index card, and move blog.html's own sitemap lastmod with it.

    blog.html has no dateModified of its own, so sitemap lastmod is its only freshness
    signal: any card added to it must stamp that line in the same commit.
    """
    os.chdir(REPO)
    s=open('blog.html',encoding='utf-8').read()
    card='<li class="post"><a href="/blog/%s.html"><img src="/blog/images/%s" width="600" height="315" fetchpriority="high" decoding="async" alt="%s"><h2>%s</h2><p>%s</p></a></li>'%(slug,thumb,alt,h2,p)
    if '/blog/%s.html'%slug in s:
        # card already exists: refresh its text in place instead of adding a duplicate
        s=re.sub(r'<li class="post"><a href="/blog/%s\.html">.*?</a></li>'%re.escape(slug), card, s, count=1, flags=re.S)
    else:
        s=s.replace('<ul class="posts">','<ul class="posts">'+card,1)
    s=s.replace('<img src="/blog/images/thumb-athkar.webp" width="600" height="315" fetchpriority="high"','<img src="/blog/images/thumb-athkar.webp" width="600" height="315" loading="lazy"',1)
    # blog.html carries its own dateModified: a card change is a page change, so it moves here
    s=re.sub(r'("@id":"https://prayertimessaudi\.com/blog\.html#blog".*?"dateModified":")[0-9]{4}-[0-9]{2}-[0-9]{2}(")',
             lambda m: m.group(1)+date+m.group(2), s, count=1, flags=re.S)
    open('blog.html','w',encoding='utf-8').write(s)
    # keep blog.html's freshness signal in step with the cards - forward only. On 27 Dec 2026
    # rebuilding an older page (athkar-sabah-masaa, 26 December) moved blog.html's lastmod
    # from 27 to 26: every build passes its own DATE_MOD here, so a rebuild of an old page
    # dragged the index backwards. The index is as fresh as its freshest card, never older
    # than it was.
    if os.path.exists('sitemap.xml'):
        sm=open('sitemap.xml',encoding='utf-8').read()
        def _forward(m):
            return m.group(1) + max(m.group(2), date) + m.group(3)
        sm2=re.sub(r'(<loc>https://prayertimessaudi\.com/blog\.html</loc><lastmod>)([^<]*)(</lastmod>)',
                   _forward, sm)
        if sm2!=sm: open('sitemap.xml','w',encoding='utf-8').write(sm2)

def add_xml(slug, date='2026-12-10'):
    os.chdir(REPO)
    s=open('articles.xml',encoding='utf-8').read()
    e='<url><loc>https://prayertimessaudi.com/blog/%s.html</loc><lastmod>%s</lastmod></url>\n'%(slug, date)
    s=s.replace('</urlset>',e+'</urlset>')
    open('articles.xml','w',encoding='utf-8').write(s)


def stamp_page(path, date=None):
    """Move a page's dateModified and its articles.xml lastmod to the publish date.

    Any edit to an existing page is a visible content change, so the page and the
    sitemap entry must carry the new date. Callers pass the date explicitly; the
    module default comes from unit.TODAY.
    """
    os.chdir(REPO)
    date = date or getattr(sys.modules.get('__main__'), 'TODAY', None) or TODAY
    s = open(path, encoding='utf-8').read()
    s2 = re.sub(r'("dateModified"\s*:\s*")[^"]*(")', lambda m: m.group(1) + date + m.group(2), s, count=1)
    if s2 != s:
        open(path, 'w', encoding='utf-8').write(s2)
    slug = os.path.basename(path)[:-5]
    x = open('articles.xml', encoding='utf-8').read()
    x2 = re.sub(r'(<loc>https://prayertimessaudi\.com/blog/%s\.html</loc><lastmod>)[^<]*(</lastmod>)' % re.escape(slug),
                r'\g<1>%s\g<2>' % date, x, count=1)
    if x2 != x:
        open('articles.xml', 'w', encoding='utf-8').write(x2)
    return date

def add_inlink(path, anchor_text, href, before):
    """Insert a related-link paragraph immediately BEFORE the block that contains `before`.

    If `before` is plain text (a heading title) the link goes before the opening tag of
    that heading, never inside it: a <p> inside <h2> is invalid HTML and rewrites the
    heading text.
    """
    os.chdir(REPO)
    s=open(path,encoding='utf-8').read()
    if href in s: return False
    add='<p><a href="%s"><strong>%s</strong></a></p>\n'%(href,anchor_text)
    assert before in s, path
    i=s.index(before)
    if not before.lstrip().startswith('<'):
        j=s.rfind('<', 0, i)
        if j != -1: i=j
    s=s[:i]+add+s[i:]
    open(path,'w',encoding='utf-8').write(s)
    stamp_page(path)
    return True
