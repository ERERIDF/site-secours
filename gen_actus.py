#!/usr/bin/env python3
"""Génère la liste des actualités et les pages courtes (titre, chapô, date) à partir de _src/_actus.json.
Les actualités qui ont une page complète écrite à la main (_src/actu_full_*.html ou dossier existant hors _src) ne sont pas écrasées."""
import json, os, html, glob, re
import vign_actus
ROOT = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(ROOT, '_src', '_actus.json'), encoding='utf-8'))
EXTRA = [
 dict(path='actualites/les-10-heures-de-lethique-en-replay-edition-2026', title="Les 10 heures de l'Éthique en replay - Édition 2026", chapo="Événement de rentrée pour les formations universitaires de l'Espace éthique Île-de-France, les « 10 heures de l'éthique » 2026 se sont déroulés autour de la thématique de la \"Santé et démocratie\", lundi 5 octobre 2026. Retrouvez sur cette page les conférences en replay.", date='21/10/2026', type='Rencontres et colloques', full=True),
 dict(path='actualites/quelle-place-pour-le-debat-public-en-bioethique-rencontre-lausanne-le-13-octobre', title="Quelle place pour le débat public en bioéthique ? Rencontre à Lausanne le 13 octobre", chapo='', date='08/10/2026', type='Rencontres et colloques'),
 dict(path='actualites/podcast-voix-du-chu-le-temps-lhopital-en-question', title='Podcast "Voix du CHU" : le temps à l\'hôpital en question', chapo='', date='08/10/2026', type='Parution'),
 dict(path='actualites/fete-de-la-science-alimentation-et-pesticides', title='Fête de la science : alimentation et pesticides', chapo='', date='08/10/2026', type='Rencontres et colloques'),
]
IMAGES = {'actualites/quelle-place-pour-le-debat-public-en-bioethique-rencontre-lausanne-le-13-octobre':'lausanne-2026.jpg','actualites/les-ateliers-du-reseau-des-structures-ethiques-20262027':'ateliers-reseau-2026-2027.jpg','actualites/les-10-heures-de-lethique-sante-et-democratie-5-octobre-2026':'10h-ethique-2026.jpg','actualites/revue-francaise-dethique-appliquee-parution-du-ndeg17-la-fin-des-metiers':'rfea-17.jpg','actualites/journee-bien-manger-ethique-et-sante-publique-de-lalimentation':'bien-manger.jpg','actualites/les-series-debats':'series-debats.jpg','actualites/podcast-voix-du-chu-le-temps-lhopital-en-question':'voix-du-chu.jpg','actualites/fete-de-la-science-alimentation-et-pesticides':'fete-science.jpg','actualites/colloque-resiliences-resistances-futurs-communs-1er-et-2-octobre-2026':'resiliences-2026.jpg','actualites/universite-dete-ethique-et-maladies-neuro-evolutives-2026':'universite-ete-2026.jpg'}
IMAGES.update(vign_actus.REELS)
# actualités rédigées en texte simple (contenu/actualites, converties par contenu.py)
_fc = os.path.join(ROOT, '_src', '_actus_contenu.json')
CONTENU = json.load(open(_fc, encoding='utf-8')) if os.path.exists(_fc) else []
_vus = {c['path'] for c in CONTENU} | {e['path'] for e in EXTRA}
items = CONTENU + EXTRA + [a for a in A if a['path'] not in _vus]
key = lambda a: tuple(reversed([int(x) for x in a['date'].split('/')]))
items.sort(key=key, reverse=True)
# pages complètes : reconnues par leur adresse (meta "paths"), pas par le nom de fichier
FULL = {}
for _f in glob.glob(os.path.join(ROOT, '_src', 'actu_full_*.html')):
    _m = json.loads(re.match(r'<!--(.*?)-->', open(_f, encoding='utf-8').read(), re.S).group(1))
    for _p in _m['paths']: FULL[_p] = _m
for f in glob.glob(os.path.join(ROOT, '_src', 'a_*.html')): os.remove(f)
for a in items:
    slug = a['path'].split('/')[-1]
    a['full'] = a.get('full') or a['path'] in FULL
    if a['full']: continue
    meta = dict(paths=[a['path']], title=a['title'], onglet=a['type'], date=a['date'].replace('/', '-'), active='actualites')
    if a['chapo']: meta['chapo'] = a['chapo']
    if a['path'] in IMAGES: meta['image'] = IMAGES[a['path']]
    body = ('<p class="encadre">Le texte complet de cette actualité n\'est pas repris dans la version simplifiée du site, mise en place pendant sa refonte. '
            'Pour toute information : <a href="mailto:contact@espace-ethique.org">contact@espace-ethique.org</a>.</p>\n'
            '<a class="retour" href="actualites/">← Toutes les actualités</a>\n')
    open(os.path.join(ROOT, '_src', 'a_' + slug[:80] + '.html'), 'w', encoding='utf-8').write('<!--' + json.dumps(meta, ensure_ascii=False) + '-->\n' + body)
# Vignettes
def image_complete(slug):
    m = FULL.get('actualites/' + slug)
    return m.get('image') if m else None
for a in items:
    slug = a['path'].split('/')[-1]
    a['vign'] = vign_actus.vignette(a['path'], a['title'], a['type'], image_complete(slug) or IMAGES.get(a['path']), a['date'][-4:])
# Liste
types = sorted({a['type'] for a in items})
rows = '\n'.join(
    f'<li class="li-actu" data-type="{html.escape(a["type"])}"><a href="{a["path"]}/"><span class="vg"><img src="{a["vign"]}" alt="" width="400" height="160" loading="lazy"></span><span class="tag">{html.escape(a["type"])}</span>'
    f'<b>{html.escape(a["title"])}</b><span class="date"><b>Publié le :</b> {a["date"]}</span>'
    + (f'<span class="ch">{html.escape(a["chapo"][:260])}{"…" if len(a["chapo"])>260 else ""}</span>' if a['chapo'] else '') + '</a></li>'
    for a in items)
btns = '<button type="button" class="filtre" aria-pressed="true" data-t="">Tout</button>' + ''.join(f'<button type="button" class="filtre" aria-pressed="false" data-t="{html.escape(t)}">{html.escape(t)}</button>' for t in types)
page = ('<!--' + json.dumps(dict(paths=['actualites'], title='Actualités', onglet='Actualités', chapo="Actualités, événements et rencontres de l'Espace éthique Île-de-France.", active='actualites'), ensure_ascii=False) + '-->\n'
 '<p class="lien-agenda"><a class="btn" href="agenda/">Voir l\'agenda des prochains rendez-vous</a> <a class="btn-ics btn-rss" href="actualites.xml">S\'abonner au flux RSS</a></p>\n<div class="outils"><label class="sr" for="qa">Rechercher dans les actualités</label><input id="qa" type="search" placeholder="Rechercher dans les actualités...">'
 f'<div class="filtres" role="group" aria-label="Filtrer par type">{btns}</div></div>\n<p class="compte" id="compte" aria-live="polite"></p>\n'
 f'<ul class="liste-actus" id="liste">\n{rows}\n</ul>\n<p class="vide" id="vide" hidden>Aucune actualité ne correspond à votre recherche.</p>\n'
 '<script>\n{\n const q=document.getElementById("qa"),L=[...document.querySelectorAll(".li-actu")],B=[...document.querySelectorAll(".filtre")];let t="";\n'
 ' const norm=s=>s.normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").toLowerCase();\n'
 ' function maj(){const m=norm(q.value.trim());let n=0;for(const li of L){const ok=(!t||li.dataset.type===t)&&(!m||norm(li.textContent).includes(m));li.hidden=!ok;if(ok)n++}'
 'document.getElementById("compte").textContent=n+" actualité"+(n>1?"s":"");document.getElementById("vide").hidden=n>0}\n'
 ' B.forEach(b=>b.addEventListener("click",()=>{t=b.dataset.t;B.forEach(x=>x.setAttribute("aria-pressed",x===b));maj()}));\n'
 ' q.addEventListener("input",maj);\n const p=new URLSearchParams(location.search).get("q");if(p)q.value=p;maj();\n}\n</script>\n')
open(os.path.join(ROOT, '_src', 'actualites.html'), 'w', encoding='utf-8').write(page)
# Flux RSS des 20 dernières actualités (actualites.xml)
import email.utils, datetime as _dt
from xml.sax.saxutils import escape as _x
SITE = 'https://www.espace-ethique.org/'
def _rfc(dte):
    j, m, an = [int(x) for x in dte.split('/')]
    return email.utils.format_datetime(_dt.datetime(an, m, j, 9, 0, tzinfo=_dt.timezone(_dt.timedelta(hours=1))))
_it = ''.join(f'<item><title>{_x(a["title"])}</title><link>{SITE}{a["path"]}</link><guid isPermaLink="true">{SITE}{a["path"]}</guid>'
              f'<pubDate>{_rfc(a["date"])}</pubDate><category>{_x(a["type"])}</category>'
              + (f'<description>{_x(a["chapo"])}</description>' if a['chapo'] else '') + '</item>\n' for a in items[:20])
open(os.path.join(ROOT, 'actualites.xml'), 'w', encoding='utf-8').write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>\n'
    '<title>Espace éthique Île-de-France - Actualités</title>\n<link>' + SITE + 'actualites</link>\n'
    '<atom:link href="' + SITE + 'actualites.xml" rel="self" type="application/rss+xml"/>\n'
    "<description>Actualités, événements et rencontres de l'Espace éthique Île-de-France.</description>\n<language>fr</language>\n"
    + _it + '</channel></rss>\n')
print(len(items), 'actualités,', sum(not a['full'] for a in items), 'pages courtes')

# Accueil : bloc « Actualités » (les actualités en texte simple passent devant la sélection actuelle) et « À la une »
ACCUEIL_DEFAUT = ['actualites/les-10-heures-de-lethique-en-replay-edition-2026', 'actualites/quelle-place-pour-le-debat-public-en-bioethique-rencontre-lausanne-le-13-octobre',
                  'actualites/podcast-voix-du-chu-le-temps-lhopital-en-question', 'actualites/fete-de-la-science-alimentation-et-pesticides']
par_path = {a['path']: a for a in items}
def visuel(a):
    slug = a['path'].split('/')[-1]
    img = (FULL.get(a['path']) or {}).get('image') or IMAGES.get(a['path'])
    return ('assets/img/' + img) if img else a['vign']
def carte(a):
    return (f'<a class="carte" href="{a["path"]}"><span class="tag">{html.escape(a["type"])}</span><img class="visuel" src="{visuel(a)}" alt="" width="800" height="320" loading="lazy">'
            f'<p class="date"><b>Publié le :</b> {a["date"].replace("/", "-")}</p><h4>{html.escape(a["title"])}</h4></a>')
key2 = lambda a: tuple(reversed([int(x) for x in a['date'].split('/')]))
une = sorted([c for c in CONTENU if c.get('une')], key=key2, reverse=True)
une = une[0] if une else None
choix = [c['path'] for c in sorted(CONTENU, key=key2, reverse=True) if not une or c['path'] != une['path']] + ACCUEIL_DEFAUT
vus, sel = set(), []
for p in choix:
    if p in par_path and p not in vus: vus.add(p); sel.append(par_path[p])
sel = sel[:4]
fi = os.path.join(ROOT, 'index.html'); s = open(fi, encoding='utf-8').read()
s = re.sub(r'<!--actus-->.*?<!--/actus-->', lambda m: '<!--actus--><div class="cartes">\n      ' + '\n      '.join(carte(a) for a in sel) + '\n    </div><!--/actus-->', s, flags=re.S)
if une:
    ch = html.escape(une['chapo'][:300]) + ('…' if len(une['chapo']) > 300 else '')
    bloc = (f'<article class="une">\n    <div>\n      <a class="tag" href="actualites">Actu</a>\n      <p class="date"><b>Publié le :</b> {une["date"].replace("/", "-")}</p>\n'
            f'      <h3>{html.escape(une["title"])}</h3>\n      <p>{ch}</p>\n      <a class="btn" href="{une["path"]}">Lire la suite →</a>\n    </div>\n'
            f'    <a class="une-img" href="{une["path"]}" tabindex="-1" aria-hidden="true"><img class="visuel" src="{visuel(une)}" alt="" width="800" height="320"></a>\n  </article>')
else:
    bloc = open(os.path.join(ROOT, '_src', '_une_defaut.part'), encoding='utf-8').read()
s = re.sub(r'<!--une-->.*?<!--/une-->', lambda m: '<!--une-->' + bloc + '<!--/une-->', s, flags=re.S)
open(fi, 'w', encoding='utf-8').write(s)
