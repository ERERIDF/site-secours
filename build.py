#!/usr/bin/env python3
"""Génère les pages du site provisoire à partir des fragments _src/*.html.
Chaque fragment commence par un commentaire JSON : <!--{"paths":[...],"title":...}-->"""
import json, os, re, glob, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
# Adresses identiques au site actuel : sans « / » final (/actualites/une-actu et non /actualites/une-actu/).
# Chaque page est écrite en chemin.html : GitHub Pages sert /chemin à partir de chemin.html, sans redirection.
def sans_slash(s):
    return re.sub(r'((?:href|action)=")(?!https?:|mailto:|tel:|#|/)([^"#?]*[^"#?/.])/(?=["#?])', r'\1\2', s)
idx = sans_slash(open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read())
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx)
# Numéro de version dans l'adresse des styles et scripts : un navigateur qui garde l'ancienne version en cache la recharge dès qu'elle change
import hashlib
for _f in ('assets/css/site.css', 'assets/js/anim.js'):
    _v = hashlib.md5(open(os.path.join(ROOT, _f), 'rb').read()).hexdigest()[:8]
    idx = re.sub(r'(src|href)="' + re.escape(_f) + r'(\?v=[0-9a-f]+)?"', lambda m: f'{m.group(1)}="{_f}?v={_v}"', idx)
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx)
HEAD = idx.split('<main id="contenu">')[0]
FOOT = idx.split('</main>')[1]
# Mesure d'audience GoatCounter (sans cookie) : code du compte, ex. 'espace-ethique' pour espace-ethique.goatcounter.com.
# Vide = aucun script. Le comptage ne se déclenche que sur le domaine définitif (pas sur github.io ni l'aperçu).
_reg = os.path.join(ROOT, '_src', '_reglages.json')
REGLAGES = json.load(open(_reg, encoding='utf-8')) if os.path.exists(_reg) else {}
GOATCOUNTER = re.sub(r'[^a-z0-9-]', '', (REGLAGES.get('statistiques') or '').lower())
open(os.path.join(ROOT, '_src', '_audience.inc'), 'w', encoding='utf-8').write(
    '<h3>Mesure d\'audience</h3>\n<p>Pour connaître la fréquentation du site, nous utilisons GoatCounter, un outil de statistiques sans cookie. '
    'Il ne conserve ni l\'adresse IP ni l\'identité des visiteurs : seules des données agrégées sont enregistrées (pages vues, site d\'origine, navigateur et système, langue, taille d\'écran, pays déduit de l\'adresse IP). Ses serveurs sont situés en Finlande et en Allemagne. '
    'Voir la <a href="https://www.goatcounter.com/help/privacy" rel="noopener">politique de confidentialité de GoatCounter</a>.</p>\n' if GOATCOUNTER else '')
STATS = ('<!--stats--><script data-stats>if(location.hostname==="www.espace-ethique.org"){var s=document.createElement("script");'
         's.async=1;s.src="https://gc.zgo.at/count.js";s.dataset.goatcounter="https://' + GOATCOUNTER + '.goatcounter.com/count";'
         'document.head.appendChild(s)}</script><!--/stats-->\n') if GOATCOUNTER else ''
idx = re.sub(r'<!--stats-->.*?<!--/stats-->\n', '', idx, flags=re.S).replace('</body>', STATS + '</body>', 1)
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(idx)
FOOT = idx.split('</main>')[1]
SITE = 'https://www.espace-ethique.org'   # domaine définitif (aperçus de partage, adresse canonique, plan du site)
# Phase de veille ou de test : pages non indexées, pas de fichier CNAME (aucun lien avec le domaine réel).
# Le jour de la bascule : python3 build.py --bascule (indexation autorisée + fichier CNAME).
BASCULE = '--bascule' in sys.argv or REGLAGES.get('bascule', '').lower().startswith('o')
NOINDEX = not BASCULE
CNAME = os.path.join(ROOT, 'CNAME')
if BASCULE: open(CNAME, 'w').write('www.espace-ethique.org\n')
elif os.path.exists(CNAME): os.remove(CNAME)
import html as _h
import datetime as _dt
AUJ = _dt.date.today().isoformat()
def bloc_meta(meta, path):
    url = SITE + '/' + path.strip('/')
    titre = _h.escape(f'{meta["title"]} | Espace éthique Île-de-France', quote=True)
    desc = re.sub(r'<[^>]+>', '', meta.get('chapo') or "Espace éthique Île-de-France : formations universitaires, ressources, observatoire des pratiques éthiques et actualités.")
    desc = _h.escape(_h.unescape(desc)[:200], quote=True)
    img = SITE + '/assets/img/' + (meta.get('image') or 'partage.jpg')
    return ('<!--meta-->' + ('<meta name="robots" content="noindex">\n' if NOINDEX else '') +
            f'<meta name="description" content="{desc}">\n<link rel="canonical" href="{url}">\n'
            '<meta property="og:type" content="website">\n<meta property="og:site_name" content="Espace éthique Île-de-France">\n<meta property="og:locale" content="fr_FR">\n'
            f'<meta property="og:title" content="{titre}">\n<meta property="og:description" content="{desc}">\n<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{img}">\n<meta name="twitter:card" content="summary_large_image"><!--/meta-->')
MENU = {'ressources': 'ressources', 'publications': 'ressources/revues-et-publications/lespace-ethiqueidf-chartes-cahiers-magazines', 'formations': 'formations', 'poles': 'recherche', 'actualites': 'actualites'}

def rel(s, pre):
    return re.sub(r'(href|src|action)="(?!https?:|mailto:|tel:|#|/)(\./)?', lambda m: f'{m.group(1)}="{pre}', s)

def page(meta, body, path):
    depth = max(len([p for p in path.strip('/').split('/') if p]) - 1, 0)   # chemin.html est dans le dossier parent
    pre = '../' * depth
    h = HEAD.replace('<title>Espace éthique/Ile-de-France | Au service des valeurs du soin</title>',
                     f'<title>{meta["title"]} | Espace éthique/Ile-de-France</title>')
    h = re.sub(r'<!--meta-->.*?<!--/meta-->', lambda m: bloc_meta(meta, path), h, flags=re.S)
    if meta.get('redirect'):
        h = h.replace('</title>', '</title>\n<meta http-equiv="refresh" content="' + str(meta.get('delai', 0)) + '; url=' + meta['redirect'] + '">', 1)
    if meta.get('nocarrousel'):
        h = re.sub(r'<section class="carrousel".*?</section>\n', '', h, flags=re.S)
    else:
        h = re.sub(r'<section class="carrousel".*?</section>\n', '', h, flags=re.S)  # carrousel seulement sur l'accueil
    if meta.get('active'):
        h = h.replace(f'href="{MENU[meta["active"]]}">', f'href="{MENU[meta["active"]]}" aria-current="page">', 1)
    h = rel(h, pre)
    on = f'<p class="onglet">{meta["onglet"]}</p>\n' if meta.get('onglet') else ''
    ch = f'<p class="chapo">{meta["chapo"]}</p>\n' if meta.get('chapo') else ''
    dt = f'<p class="date"><b>Publié le :</b> {meta["date"]}</p>\n' if meta.get('date') else ''
    h1 = meta.get('h1', meta['title'])
    if meta.get('image'):
        dt += f'<img class="visuel banniere" src="assets/img/{meta["image"]}" alt="" width="800" height="320">\n'
    SANS_CARTES = {'', 'actualites', 'agenda', 'newsletter', 'ressources', 'rechercher', '404.html',
                   'revue', 'equipe', 'contact', 'mentions-legales', 'accessibilite', 'recherche'}
    if path not in SANS_CARTES and not meta.get('large') and not meta.get('redirect'):
        import articles   # cartes-liens partout ; menu latéral collant pour les articles sans sommaire
        article = (path.startswith('actualites/') or path.startswith('ressources/') or path.startswith('programme-')) and '<aside' not in body
        retour = ('actualites', 'Toutes les actualités') if path.startswith('actualites/') else ('recherche', 'Les pôles') if path.startswith('programme-') else ('ressources', 'Toutes les ressources')
        body = articles.enrichit(body, retour, menu=article)
    if '<aside' in body:
        aside, rest = body.split('</aside>', 1)
        inner = f'<div class="avec-sommaire">{aside}</aside><div class="corps">{rest}</div></div>'
    else:
        inner = f'<div class="corps">{body}</div>'
    cls = 'page large' if meta.get('large') else 'page'
    main = f'<main id="contenu"><div class="wrap">\n<article class="{cls}">\n{on}<h1>{h1}</h1>\n{ch}{dt}{inner}\n</article>\n</div></main>'
    # le script du carrousel n'a rien à faire hors accueil
    foot = re.sub(r'<script>.*?</script>\n', '', FOOT, flags=re.S)
    return re.sub(r'href=""', 'href="./"', sans_slash(h + rel(main, pre) + rel(foot, pre)))   # lien vers l'accueil depuis une page de premier niveau

def renvoi(cible, path):
    # ancienne adresse (alias) : renvoi immédiat vers l'adresse principale, sans contenu en double
    pre = '../' * max(len(path.strip('/').split('/')) - 1, 0)
    url = SITE + '/' + cible
    return ('<!DOCTYPE html>\n<html lang="fr"><head><meta charset="utf-8">\n<title>Espace éthique Île-de-France</title>\n'
            f'<link rel="canonical" href="{url}">\n<meta http-equiv="refresh" content="0; url={pre}{cible}">\n'
            f'<script>location.replace("{pre}{cible}"+location.hash)</script>\n</head><body>\n'
            f'<p>Cette page a changé d\'adresse : <a href="{pre}{cible}">{url}</a></p>\n</body></html>\n')

n = 0
METAS = []
for f in sorted(glob.glob(os.path.join(ROOT, '_src', '*.html'))):
    src = open(f, encoding='utf-8').read()
    m = re.match(r'\s*<!--(.*?)-->', src, re.S)
    meta = json.loads(m.group(1)); body = src[m.end():]
    METAS.append(meta)
    body = re.sub(r'\{\{(\w+)\}\}', lambda k: open(os.path.join(ROOT, '_src', '_' + k.group(1) + '.inc'), encoding='utf-8').read(), body)
    body = re.sub(r'<div class="eep-c" data-date="([\d-]+)"><a [^>]*>(.*?)</a></div>', lambda k: k.group(0) if k.group(1) >= AUJ else f'<div class="eep-c" data-date="{k.group(1)}"><span class="eep-x">{k.group(2)}</span></div>', body, flags=re.S)
    body = re.sub(r'<div class="date-c" data-date="([\d-]+)"', lambda k: k.group(0) if k.group(1) >= AUJ else f'<div class="date-c passe" data-date="{k.group(1)}"', body)
    for k, p in enumerate(meta['paths']):
        out = os.path.join(ROOT, p if p == '404.html' else p + '.html')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if p == '404.html':  # la 404 est servie à n'importe quelle profondeur : liens absolus
            html = re.sub(r'(href|src|action)="(?!https?:|mailto:|#|/)(\./)?', r'\1="/', page(meta, body, ''))
        elif k == 0:
            html = page(meta, body, p)
        else:
            html = renvoi(meta['paths'][0], p)
        open(out, 'w', encoding='utf-8').write(html); n += 1
print(n, 'pages générées')

# Index de recherche sur tout le site (assets/js/index-recherche.js)
import html as H
def texte(x):
    x = re.sub(r'<(script|style|iframe|noscript)[^>]*>.*?</\1>', ' ', x, flags=re.S)
    x = re.sub(r'<a class="retour".*?</a>', ' ', x, flags=re.S)
    x = re.sub(r'<[^>]+>', ' ', x)
    return re.sub(r'\s+', ' ', H.unescape(x)).strip()
EXCLUS = {'404.html', 'rechercher', 'newsletter'}
tous = {p for m in METAS for p in m['paths']}
idx_pages = []
def ajoute(u, fichier, meta=None):
    page_html = open(fichier, encoding='utf-8').read()
    art = re.search(r'<article class="page[^"]*">(.*?)</article>', page_html, re.S)
    if not art: return
    a = art.group(1)
    t = texte(re.search(r'<h1>(.*?)</h1>', a, re.S).group(1))
    o = texte(m.group(1)) if (m := re.search(r'<p class="onglet">(.*?)</p>', a, re.S)) else ''
    c = texte(m.group(1)) if (m := re.search(r'<p class="chapo">(.*?)</p>', a, re.S)) else ''
    d = texte(m.group(1)) if (m := re.search(r'<p class="date"><b>Publié le :</b>(.*?)</p>', a, re.S)) else ''
    corps = re.split(r'<p class="date">.*?</p>|<p class="chapo">.*?</p>', a, flags=re.S)[-1]
    idx_pages.append({'u': u.strip('/'), 't': t, 'o': o, 'c': c, 'd': d, 'x': texte(corps)[:6000]})
for meta in METAS:
    p = meta['paths'][0]
    if p in EXCLUS or meta.get('redirect'): continue
    ajoute(p, os.path.join(ROOT, p + '.html'), meta)
open(os.path.join(ROOT, 'assets', 'js', 'index-recherche.js'), 'w', encoding='utf-8').write(
    '/* Index généré par build.py */\nwindow.IDX=' + json.dumps(idx_pages, ensure_ascii=False, separators=(',', ':')) + ';\n')
print(len(idx_pages), 'pages indexées')

# Plan du site et robots.txt (servis à la racine du domaine définitif)
urls = [SITE + '/'] + [SITE + '/' + m['paths'][0].strip('/') for m in METAS if m['paths'][0] not in EXCLUS and not m.get('redirect')]
open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
print(len(urls), 'adresses dans le plan du site', '(pages en noindex : phase de veille)' if NOINDEX else '(BASCULE : indexation autorisée, fichier CNAME écrit)')
# L'accueil (index.html, écrit à la main) suit le même réglage d'indexation
_s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
_avec = '<!--meta--><meta name="robots" content="noindex">\n'
if NOINDEX and _avec not in _s: _s = _s.replace('<!--meta-->', _avec, 1)
if not NOINDEX: _s = _s.replace(_avec, '<!--meta-->', 1)
open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(_s)
