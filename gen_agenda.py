#!/usr/bin/env python3
"""Agenda : page /agenda/ (_src/agenda.html) et bandeau « Prochains rendez-vous » de l'accueil (entre <!--agenda--> et <!--/agenda--> dans index.html).
Source : _src/_agenda.json (debut, fin facultative, type, titre, infos, lien, action).
Les rendez-vous passés sont masqués dans le navigateur (data-fin comparée à la date du jour), sans regénérer le site."""
import json, os, html, datetime, re
ROOT = os.path.dirname(os.path.abspath(__file__))
E = sorted(json.load(open(os.path.join(ROOT, '_src', '_agenda.json'), encoding='utf-8')), key=lambda e: e['debut'])
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
MOIS_C = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']
JOURS = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
d = lambda s: datetime.date.fromisoformat(s)
esc = html.escape

def externe(l): return l.startswith('http')
def a_attrs(l): return f'href="{esc(l)}"' + (' rel="noopener"' if externe(l) else '')

def pastille(e):
    a, b = d(e['debut']), d(e.get('fin', e['debut']))
    jour = f'{a.day}' if a == b else f'{a.day}-{b.day}'
    return f'<span class="cal" aria-hidden="true"><b>{jour}</b><span>{MOIS_C[a.month-1]}</span></span>'

def date_longue(e):
    a, b = d(e['debut']), d(e.get('fin', e['debut']))
    if a == b: return f'{JOURS[a.weekday()].capitalize()} {a.day} {MOIS[a.month-1]} {a.year}'
    return f'{JOURS[a.weekday()].capitalize()} {a.day} et {JOURS[b.weekday()]} {b.day} {MOIS[b.month-1]} {b.year}'

# Fichiers .ics « Ajouter à mon agenda » (un par rendez-vous, dans agenda/ics/)
SITE = 'https://www.espace-ethique.org/'
DIR_ICS = os.path.join(ROOT, 'agenda', 'ics')
os.makedirs(DIR_ICS, exist_ok=True)
for v in os.listdir(DIR_ICS):
    if v.endswith('.ics'): os.remove(os.path.join(DIR_ICS, v))
VTZ = ('BEGIN:VTIMEZONE\r\nTZID:Europe/Paris\r\nBEGIN:DAYLIGHT\r\nTZOFFSETFROM:+0100\r\nTZOFFSETTO:+0200\r\nTZNAME:CEST\r\n'
       'DTSTART:19700329T020000\r\nRRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU\r\nEND:DAYLIGHT\r\nBEGIN:STANDARD\r\nTZOFFSETFROM:+0200\r\n'
       'TZOFFSETTO:+0100\r\nTZNAME:CET\r\nDTSTART:19701025T030000\r\nRRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU\r\nEND:STANDARD\r\nEND:VTIMEZONE\r\n')
def ics_txt(t): return t.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')
def plie(l):   # lignes de 75 octets au plus (norme iCalendar)
    out, b = [], l.encode('utf-8')
    while len(b) > 75:
        i = 75
        while (b[i] & 0xC0) == 0x80: i -= 1
        out.append(b[:i].decode('utf-8')); b = b' ' + b[i:]
    out.append(b.decode('utf-8')); return '\r\n'.join(out)
def fichier_ics(e):
    a, b = d(e['debut']), d(e.get('fin', e['debut']))
    slug = re.sub(r'[^a-z0-9]+', '-', __import__('unicodedata').normalize('NFKD', e['titre']).encode('ascii', 'ignore').decode().lower()).strip('-')[:60]
    nom = f'{e["debut"]}-{slug}.ics'
    h = re.search(r'(\d{1,2})\s?h\s?(\d{2})?(?:\s*(?:-|à)\s*(\d{1,2})\s?h\s?(\d{2})?)?', e.get('infos', ''))
    if h:   # horaire précisé dans « infos » (ex. 12h-13h, 13 h, 9h30-17h)
        deb = f'DTSTART;TZID=Europe/Paris:{a:%Y%m%d}T{int(h.group(1)):02d}{int(h.group(2) or 0):02d}00'
        fin = f'DTEND;TZID=Europe/Paris:{b:%Y%m%d}T{int(h.group(3)):02d}{int(h.group(4) or 0):02d}00' if h.group(3) else ''
    else:   # journée entière
        deb = f'DTSTART;VALUE=DATE:{a:%Y%m%d}'; fin = f'DTEND;VALUE=DATE:{b + datetime.timedelta(days=1):%Y%m%d}'
    lien = e['lien'] if externe(e['lien']) else SITE + e['lien'].lstrip('/')
    lieu = e.get('infos', '').split('·')[-1].strip()
    lignes = ['BEGIN:VEVENT', f'UID:{e["debut"]}-{slug}@espace-ethique.org', f'DTSTAMP:{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%M%SZ}',
              deb] + ([fin] if fin else []) + [f'SUMMARY:{ics_txt(e["titre"])}', f'LOCATION:{ics_txt(lieu)}',
              f'DESCRIPTION:{ics_txt(e["type"] + " - Espace éthique Île-de-France. " + lien)}', f'URL:{lien}', 'END:VEVENT']
    corps = 'BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Espace ethique Ile-de-France//Agenda//FR\r\nCALSCALE:GREGORIAN\r\nMETHOD:PUBLISH\r\n' + \
            (VTZ if h else '') + '\r\n'.join(plie(l) for l in lignes) + '\r\nEND:VCALENDAR\r\n'
    open(os.path.join(DIR_ICS, nom), 'w', encoding='utf-8', newline='').write(corps)
    return 'agenda/ics/' + nom
for e in E: e['ics'] = fichier_ics(e)

# Page agenda, regroupée par mois
blocs, mois_cour = [], None
for e in E:
    a = d(e['debut']); cle = (a.year, a.month)
    if cle != mois_cour:
        if mois_cour: blocs.append('</ul></section>')
        blocs.append(f'<section class="mois-agenda"><h2>{MOIS[a.month-1].capitalize()} {a.year}</h2><ul class="agenda">')
        mois_cour = cle
    blocs.append(
        f'<li class="rdv" data-fin="{e.get("fin", e["debut"])}">{pastille(e)}<div><small>{esc(e["type"])}</small>'
        f'<b>{esc(e["titre"])}</b><span class="quand">{date_longue(e)} · {esc(e["infos"])}</span>'
        f'<span class="rdv-act"><a class="btn" {a_attrs(e["lien"])}>{esc(e["action"])}</a>'
        + (f'<a class="btn btn-art" href="{esc(e["article"])}">Lire l\'article</a>' if e.get("article") and e["article"] != e["lien"] else '') +
        f'<a class="btn-ics" href="{e["ics"]}" download>Ajouter à mon agenda</a></span></div></li>')
if mois_cour: blocs.append('</ul></section>')
meta = dict(paths=['agenda'], title='Agenda', onglet='Agenda', active='actualites',
            chapo="Les prochains rendez-vous de l'Espace éthique Île-de-France : ateliers de l'Observatoire, séries-débats, journées du réseau.")
page = ('<!--' + json.dumps(meta, ensure_ascii=False) + '-->\n' + '\n'.join(blocs) +
        '\n<p class="vide" id="agenda-vide" hidden>Aucun rendez-vous à venir pour le moment. Retrouvez nos dernières <a href="actualites/">actualités</a>.</p>\n'
        '<p>Pour ne rien manquer, <a href="newsletter/">abonnez-vous à la lettre d\'information</a>.</p>\n')
open(os.path.join(ROOT, '_src', 'agenda.html'), 'w', encoding='utf-8').write(page)

# Bandeau de l'accueil (les 6 premiers ; le navigateur n'affiche que les 3 prochains)
items = ''.join(
    f'<li class="rdv" data-fin="{e.get("fin", e["debut"])}"><a {a_attrs(e.get("article") or e["lien"])}>{pastille(e)}<span class="rdv-txt"><small>{esc(e["type"])}</small>'
    f'<b>{esc(e["titre"])}</b><span class="quand">{esc(e["infos"])}</span></span></a></li>' for e in E[:6])
bandeau = ('<!--agenda--><section class="prochains" aria-labelledby="titre-agenda"><div class="wrap">'
           '<h2 id="titre-agenda">Prochains rendez&#8209;vous</h2>'
           f'<ul class="agenda-court">{items}</ul>'
           '<a class="plus" href="agenda/">› Tout l\'agenda</a></div></section><!--/agenda-->')
f = os.path.join(ROOT, 'index.html'); s = open(f, encoding='utf-8').read()
if '<!--agenda-->' in s: s = re.sub(r'<!--agenda-->.*?<!--/agenda-->', lambda m: bandeau, s, flags=re.S)
else: s = s.replace('<main id="contenu">\n', '<main id="contenu">\n' + bandeau + '\n', 1)  # en tête du contenu de l'accueil, juste sous le carrousel
open(f, 'w', encoding='utf-8').write(s)
print(len(E), 'rendez-vous')
