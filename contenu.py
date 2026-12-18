#!/usr/bin/env python3
"""Contenus rédigés en texte simple dans le dossier « contenu » (modifiables directement sur github.com).

contenu/actualites/*.txt  ->  pages d'actualité (_src/actu_full_<adresse>.html) + liste (_src/_actus_contenu.json)
contenu/agenda.txt        ->  _src/_agenda.json (lu par gen_agenda.py)
contenu/images/*          ->  bandeaux 800x320 (assets/img/contenu-<adresse>.jpg)
contenu/reglages.txt      ->  _src/_reglages.json (lu par build.py : bascule, statistiques)

Les fichiers dont le nom commence par « _ » (comme _modele.txt) sont ignorés.
Une erreur dans un fichier n'empêche pas la publication du reste : elle est signalée dans le journal."""
import os, re, json, html, glob, datetime, unicodedata, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(ROOT, 'contenu')
SRC = os.path.join(ROOT, '_src')
TYPES = ["Actualité de l'Espace éthique", 'Actualité du réseau IDF', 'Initiative', 'Parution', 'Rencontres et colloques']
alertes = []

def alerte(fichier, msg):
    alertes.append(f'{os.path.relpath(fichier, ROOT)} : {msg}')

def slug(t):
    t = unicodedata.normalize('NFD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:90].rstrip('-')

def date_fr(v):
    """JJ/MM/AAAA (ou AAAA-MM-JJ) -> date"""
    v = v.strip()
    m = re.fullmatch(r'(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})', v)
    if m: return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    return datetime.date.fromisoformat(v)

def entete(texte):
    """Lignes « clé: valeur » jusqu'à la ligne ---, puis le corps."""
    tete, _, corps = texte.partition('\n---')
    champs = {}
    for l in tete.splitlines():
        if l.strip().startswith('#') or ':' not in l: continue
        k, v = l.split(':', 1)
        champs[unicodedata.normalize('NFC', k.strip().lower())] = v.strip()
    return champs, corps.lstrip('-').strip('\n')

# ---------- texte simple -> HTML ----------
def en_ligne(t):
    seul = re.fullmatch(r'\s*\[[^\]]+\]\([^)\s]+\)\s*', t) is not None   # lien seul sur sa ligne : il deviendra un bouton
    t = html.escape(t, quote=False)
    cl = '' if seul else ' class="en-ligne"'
    t = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'<a{cl} href="{html.escape(m.group(2))}">{m.group(1)}</a>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<i>\1</i>', t)
    t = t.replace(' -- ', ' - ')
    return t

def youtube(u):
    m = re.search(r'(?:youtu\.be/|v=|embed/|shorts/)([\w-]{11})', u)
    return m.group(1) if m else None

def corps_html(texte, titre):
    out, liste, para = [], None, []
    def fin_para():
        if para: out.append('<p>' + en_ligne(' '.join(para)) + '</p>'); para.clear()
    def fin_liste():
        nonlocal liste
        if liste: out.append(f'<{liste[0]}>' + ''.join(f'<li>{en_ligne(x)}</li>' for x in liste[1]) + f'</{liste[0]}>'); liste = None
    for l in texte.splitlines():
        s = l.strip()
        if not s: fin_para(); fin_liste(); continue
        m = re.match(r'(#{2,3})\s+(.*)', s)
        if m:
            fin_para(); fin_liste(); n = len(m.group(1)); out.append(f'<h{n}>{en_ligne(m.group(2))}</h{n}>'); continue
        m = re.match(r'([-*•]|\d+[.)])\s+(.*)', s)
        if m:
            fin_para(); typ = 'ol' if m.group(1)[0].isdigit() else 'ul'
            if not liste or liste[0] != typ: fin_liste(); liste = (typ, [])
            liste[1].append(m.group(2)); continue
        if s.startswith('>'):
            fin_para(); fin_liste(); out.append('<blockquote><p>' + en_ligne(s.lstrip('> ')) + '</p></blockquote>'); continue
        v = youtube(s) if re.fullmatch(r'https?://\S+', s) else None
        if v:
            fin_para(); fin_liste()
            out.append(f'<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{v}" title="{html.escape(titre)} (vidéo)" loading="lazy" allowfullscreen></iframe></div>'); continue
        if re.fullmatch(r'https?://\S+', s):     # adresse seule sur sa ligne : lien
            fin_para(); fin_liste(); out.append(f'<p><a href="{html.escape(s)}">{html.escape(s)}</a></p>'); continue
        fin_liste(); para.append(s)
    fin_para(); fin_liste()
    return '\n'.join(out)

# ---------- images ----------
def bandeau(nom, cle, fichier):
    from PIL import Image
    src = os.path.join(C, 'images', nom)
    if not os.path.isfile(src):
        alerte(fichier, f'image « {nom} » introuvable dans contenu/images (page publiée sans visuel)'); return None
    dst_nom = f'contenu-{cle}.jpg'; dst = os.path.join(ROOT, 'assets', 'img', dst_nom)
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src): return dst_nom
    im = Image.open(src).convert('RGB')
    r = 800 / 320
    if im.width / im.height > r:
        w = int(im.height * r); x = (im.width - w) // 2; im = im.crop((x, 0, x + w, im.height))
    else:
        h = int(im.width / r); y = (im.height - h) // 2; im = im.crop((0, y, im.width, y + h))
    im.resize((800, 320), Image.LANCZOS).save(dst, quality=86, optimize=True, progressive=True)
    # vignette de la liste à refaire
    v = os.path.join(ROOT, 'assets', 'img', 'vign-actus', cle + '.jpg')
    if os.path.exists(v): os.remove(v)
    return dst_nom

# ---------- actualités ----------
liste = []
for f in sorted(glob.glob(os.path.join(C, 'actualites', '*.txt'))):
    if os.path.basename(f).startswith('_'): continue
    try:
        ch, corps = entete(open(f, encoding='utf-8').read())
        titre = ch.get('titre', '').strip()
        if not titre: alerte(f, 'pas de titre : fichier ignoré'); continue
        try: d = date_fr(ch.get('date', ''))
        except Exception: alerte(f, f'date « {ch.get("date","")} » illisible (attendu JJ/MM/AAAA) : fichier ignoré'); continue
        typ = ch.get('type') or TYPES[0]
        if typ not in TYPES: alerte(f, f'type « {typ} » inconnu, remplacé par « {TYPES[0]} »'); typ = TYPES[0]
        cle = slug(ch.get('adresse') or titre)
        path = 'actualites/' + cle
        meta = dict(paths=[path], title=titre, onglet=typ, date=d.strftime('%d-%m-%Y'), active='actualites')
        if ch.get('chapo'): meta['chapo'] = ch['chapo']
        if ch.get('image'):
            img = bandeau(ch['image'], cle, f)
            if img: meta['image'] = img
        b = corps_html(corps, titre) + '\n<a class="retour" href="actualites">← Toutes les actualités</a>\n'
        open(os.path.join(SRC, f'actu_full_{cle}.html'), 'w', encoding='utf-8').write('<!--' + json.dumps(meta, ensure_ascii=False) + '-->\n' + b)
        une = ch.get('a la une', ch.get('à la une', '')).lower().startswith('o')
        liste.append(dict(path=path, title=titre, chapo=ch.get('chapo', ''), date=d.strftime('%d/%m/%Y'), type=typ, full=True, une=une, image=meta.get('image')))
    except Exception as e:
        alerte(f, f'erreur inattendue ({e}) : fichier ignoré')
# pages d'actualité produites par un fichier texte supprimé depuis : on les retire
garde = {f'actu_full_{a["path"].split("/")[-1]}.html' for a in liste}
ancien = os.path.join(SRC, '_actus_contenu.json')
if os.path.exists(ancien):
    for a in json.load(open(ancien, encoding='utf-8')):
        n = f'actu_full_{a["path"].split("/")[-1]}.html'
        if n not in garde:
            cle_a = a['path'].split('/')[-1]
            for v in (os.path.join(SRC, n), os.path.join(ROOT, a['path'] + '.html'), os.path.join(ROOT, 'assets', 'img', 'vign-actus', cle_a + '.jpg')):
                if os.path.exists(v): os.remove(v)
# bandeaux d'actualités retirées
_imgs = {a.get('image') for a in liste}
for v in glob.glob(os.path.join(ROOT, 'assets', 'img', 'contenu-*.jpg')):
    if os.path.basename(v) not in _imgs: os.remove(v)
json.dump(liste, open(ancien, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- agenda ----------
fa = os.path.join(C, 'agenda.txt')
if os.path.exists(fa):
    E = []
    for i, bloc in enumerate(re.split(r'\n\s*\n', open(fa, encoding='utf-8').read())):
        ch = {}
        for l in bloc.splitlines():
            if l.strip().startswith('#') or ':' not in l: continue
            k, v = l.split(':', 1); ch[k.strip().lower()] = v.strip()
        if not ch: continue
        try:
            e = dict(debut=date_fr(ch['date']).isoformat(), type=ch.get('type', ''), titre=ch['titre'],
                     infos=ch.get('infos', ''), lien=ch.get('lien', 'agenda'), action=ch.get('bouton', 'En savoir plus'))
            if ch.get('fin'): e['fin'] = date_fr(ch['fin']).isoformat()
            if ch.get('article'): e['article'] = ch['article']
            E.append(e)
        except Exception as x:
            alerte(fa, f'rendez-vous n°{i + 1} ignoré (date ou titre manquant ou illisible : {x})')
    json.dump(E, open(os.path.join(SRC, '_agenda.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- réglages ----------
fr = os.path.join(C, 'reglages.txt'); R = {}
if os.path.exists(fr):
    R, _ = entete(open(fr, encoding='utf-8').read() + '\n---')
json.dump(R, open(os.path.join(SRC, '_reglages.json'), 'w', encoding='utf-8'), ensure_ascii=False)

print(len(liste), 'actualité(s) en texte simple,', len(E) if os.path.exists(fa) else 0, 'rendez-vous')
for a in alertes:
    print('ATTENTION', a)
    if os.environ.get('GITHUB_ACTIONS'): print(f'::warning::{a}')
