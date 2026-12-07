#!/usr/bin/env python3
"""Mise en forme des pages d'article (actualités et ressources), appelée par build.py.
- Les liens de fin d'article (listes de documents, paragraphes qui ne contiennent qu'un lien, boutons)
  deviennent des cartes-liens avec un picto selon la nature du lien (PDF, vidéo, inscription, livre, page du site, site externe).
- Un menu latéral collant (comme sur le site actuel) reprend le sommaire (titres de niveau 2) et les liens de la page."""
import re, html, unicodedata
from urllib.parse import urlsplit

TITRE_LIENS = re.compile(r'lien|savoir|aller plus loin|ressource|document|programme|replay|voir aussi|à lire|télécharg', re.I)

def nature(href, texte):
    h = href.lower(); t = texte.lower()
    if h.startswith('mailto:'): return 'mail', 'Courriel'
    if h.split('?')[0].endswith('.pdf'): return 'pdf', 'PDF'
    ext = re.search(r'\.(jpe?g|png|eps|zip|docx?|xlsx?|pptx?|odt)$', h.split('?')[0])
    if ext: return 'pdf', ext.group(1).upper().replace('JPG', 'JPEG')
    if 'youtu' in h or 'vimeo' in h or 'replay' in t or 'vidéo' in t: return 'video', 'Vidéo'
    if 'evenium' in h or 'forms.' in h or 'inscri' in t: return 'agenda', 'Inscription'
    if any(k in h for k in ('cairn', 'eres', 'openedition', 'librair', 'editions', 'revue')) or any(k in t for k in ('ouvrage', 'livre', 'numéro', 'revue')):
        dom = urlsplit(href).netloc.replace('www.', '') if h.startswith('http') else 'Sur le site'
        return 'livre', dom
    if not h.startswith('http'): return 'page', 'Sur le site'
    return 'web', urlsplit(href).netloc.replace('www.', '')

def carte(a_html, extra=''):
    m = re.match(r'<a\b([^>]*)>(.*?)</a>', a_html, re.S)
    attrs, txt = m.group(1), m.group(2)
    mx = re.search(r'\s*data-ex="([^"]*)"', attrs)
    if mx:
        attrs = attrs.replace(mx.group(0), '')
        if not extra: extra = html.unescape(mx.group(1))
    attrs = re.sub(r'\s*class="[^"]*"', '', attrs)
    href = re.search(r'href="([^"]*)"', attrs).group(1)
    brut = html.unescape(re.sub(r'<[^>]+>', '', txt)).strip()
    k, lab = nature(href, brut)
    txt = re.sub(r'\s*(→|&rarr;)\s*$', '', txt)
    mp = re.search(r'\s*\(((?:PDF|JPE?G|PNG|EPS|ZIP|DOCX?)[^)]*)\)\s*$', txt, re.I)
    if mp and k == 'pdf':
        txt = txt[:mp.start()]; lab = mp.group(1)
    ex = f'<span class="lien-x">{extra.strip()}</span>' if extra.strip() else ''
    return (f'<a class="lien-c lien-{k}"{attrs}><span class="lien-i" aria-hidden="true"></span>'
            f'<span class="lien-t">{txt.strip()}{ex}<span class="lien-k">{lab}</span></span></a>'), (href, txt.strip(), k)


GENERIQUES = {'ici', 'ce lien', 'en savoir plus', 'le lien suivant', 'lien suivant', 'sur ce lien', 'lien', 'cliquez ici', 'le site', 'ce site', 'site', 'en ligne', 'cette page', 'sur le site'}

def nettoie_titre(t):
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'^(→|&rarr;|>)\s*', '', t)
    t = re.sub(r'\s*\(PDF\)\s*$', '', t)
    t = re.sub(r'\s*(:|→|&rarr;|\.)\s*$', '', t)
    t = re.sub(r'\s+(ici|en cliquant ici|sur ce lien|via ce lien|à cette adresse)$', '', t, flags=re.I)
    return t[:1].upper() + t[1:] if t else t

def normalise(body):
    """Ramène à la forme « paragraphe = un lien » les appels à l'action rédigés autrement :
    titres réduits à un lien, phrases courtes autour d'un lien, listes de liens."""
    # titres qui ne contiennent qu'un lien
    body = re.sub(r'<h[2-6][^>]*>\s*(<a\b[^>]*>(?:(?!</a>).)*</a>)\s*</h[2-6]>', r'<p>\1</p>', body, flags=re.S)
    # phrases courtes autour d'un lien unique
    def cta(m):
        inner = m.group(1)
        if inner.count('<a ') != 1 or re.search(r'<(?!/?(a|b|strong|em|i|br)\b)[a-z]', inner): return m.group(0)
        a = re.search(r'<a\b([^>]*)>(.*?)</a>', inner, re.S)
        if 'class="btn"' in a.group(1) and inner.strip() == a.group(0): return m.group(0)
        if 'en-ligne' in a.group(1): return m.group(0)      # lien voulu dans la phrase (texte simple)
        avant, apres = inner[:a.start()], inner[a.end():]
        txt = lambda x: html.unescape(re.sub(r'<[^>]+>', '', x)).strip()
        lt, av, ap = txt(a.group(2)), txt(avant), txt(apres)
        dehors = (av + ' ' + ap).strip()
        if not dehors: return m.group(0)
        if len(dehors) > 90 or len(lt) + len(dehors) > 190: return m.group(0)
        generique = lt.lower().strip(' .:') in GENERIQUES
        href = re.search(r'href="([^"]*)"', a.group(1)).group(1)
        if href.startswith('mailto:'):
            if ap or not av: return m.group(0)          # ligne de contact avec téléphone, etc. : on laisse
            titre, ex = nettoie_titre(av), lt            # « Contact : <adresse> » : libellé en titre, adresse dessous
            attrs = re.sub(r'\s*class="[^"]*"', '', a.group(1))
            return f'<p><a{attrs} data-ex="{html.escape(ex, quote=True)}">{html.escape(titre, quote=False)}</a></p>'
        if av.endswith(':') and not ap and not generique:
            titre, ex = nettoie_titre(lt), nettoie_titre(av)      # « Programme : <lien> »
        else:
            titre, ex = nettoie_titre(av + ' ' + ('' if generique else lt) + ' ' + ap), ''
        import os
        if os.environ.get('JOURNAL_CTA'):
            open(os.environ['JOURNAL_CTA'], 'a').write(f'{titre} || {ex} || {inner[:160]}\n')
        attrs = re.sub(r'\s*class="[^"]*"', '', a.group(1))
        exa = f' data-ex="{html.escape(ex, quote=True)}"' if ex else ''
        return f'<p><a{attrs}{exa}>{html.escape(titre, quote=False)}</a></p>'
    body = re.sub(r'<p>((?:(?!</p>).)*?<a\b(?:(?!</p>).)*)</p>', cta, body, flags=re.S)
    # listes dont chaque élément est un lien (avec au plus un court complément)
    def liste(m):
        lis = re.findall(r'<li>(.*?)</li>', m.group(2), re.S)
        if len(lis) < 1: return m.group(0)
        for li in lis:
            if li.count('<a ') != 1: return m.group(0)
            reste = re.sub(r'<a\b.*?</a>', '', li, flags=re.S)
            if len(html.unescape(re.sub(r'<[^>]+>', '', reste)).strip()) > 60: return m.group(0)
        return '<ul class="docs">' + m.group(2) + '</ul>'
    body = re.sub(r'<(ul|ol)>((?:(?!</?[uo]l\b).)*)</\1>', liste, body, flags=re.S)
    return body

LIEN_P = r'<p>\s*<a\b[^>]*>(?:(?!</a>).)*</a>\s*</p>'

def enrichit(body, retour=None, menu=True):
    liens = []
    tete = ''
    if '</aside>' in body:
        tete, body = body.split('</aside>', 1); tete += '</aside>'
    body = normalise(body)
    # 1. listes de documents
    def docs(m):
        cs = []
        for li in re.findall(r'<li>(.*?)</li>', m.group(1), re.S):
            a = re.search(r'<a\b[^>]*>.*?</a>', li, re.S)
            if not a: return m.group(0)
            reste = li.replace(a.group(0), '').strip()
            if not re.sub(r'<[^>]+>', '', reste).strip(' ,-:()'): reste = ''
            c, info = carte(a.group(0), reste)
            cs.append(c); liens.append(info)
        return '<div class="liens-g">' + ''.join(cs) + '</div>'
    body = re.sub(r'<ul class="docs">(.*?)</ul>', docs, body, flags=re.S)
    # 2. suites de paragraphes qui ne contiennent qu'un lien (ou un bouton)
    def suite(m):
        ps = re.findall(LIEN_P, m.group(2), re.S)
        avant = m.group(1)
        cs = []
        for p in ps:
            c, info = carte(re.search(r'<a\b.*</a>', p, re.S).group(0)); cs.append(c); liens.append(info)
        return avant + '<div class="liens-g">' + ''.join(cs) + '</div>\n'
    body = re.sub(r'((?:</h[234]>|</p>|</div>|</ul>|^)\s*)((?:' + LIEN_P + r'\s*)+)', suite, body, flags=re.S)
    # 3. sommaire : titres de niveau 2
    titres = []
    def ancre(m):
        t = re.sub(r'<[^>]+>', '', m.group(2)).strip()
        i = 's-' + re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFD', html.unescape(t)).encode('ascii', 'ignore').decode().lower()).strip('-')[:40]
        titres.append((i, t))
        return f'<h2{m.group(1)} id="{i}">{m.group(2)}</h2>'
    body = re.sub(r'<h2((?:(?!id=)[^>])*)>(.*?)</h2>', ancre, body, flags=re.S)
    if not menu or (len(titres) < 2 and not liens):
        return tete + body
    vus, uniq = set(), []
    for h, t, k in liens:
        if h not in vus: vus.add(h); uniq.append((h, t, k))
    a = '<aside class="sommaire som-art" aria-label="Sommaire de la page">'
    if len(titres) >= 2:
        a += '<h2>Sommaire</h2><ul>' + ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in titres) + '</ul>'
    if uniq:
        a += '<h3>Liens</h3><ul class="som-liens">' + ''.join(
            f'<li><a class="lien-{k}" href="{h}"{" rel=\"noopener\"" if h.startswith("http") else ""}>{t}</a></li>' for h, t, k in uniq) + '</ul>'
    a += f'<p class="som-retour"><a href="{retour[0]}">← {retour[1]}</a></p></aside>'
    return tete + a + body
