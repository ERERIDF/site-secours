#!/usr/bin/env python3
"""Prépare deux copies propres du site provisoire, sans les sources (_src, scripts, notes) :
  /home/claude/export/github  : exactement ce qui doit être déposé sur GitHub (+ .nojekyll)
  /home/claude/export/apercu  : même site pour l'aperçu Claude, liens de pages complétés par « .html »
     (l'hébergeur de l'aperçu ne sait pas servir /chemin à partir de chemin.html).
Lancer après build.py."""
import os, re, shutil, glob, urllib.parse

import sys
SRC = os.path.dirname(os.path.abspath(__file__))
OUT = '/home/claude/export'
CI = len(sys.argv) > 1   # GitHub Actions : python3 export_site.py _site
PUBLIC = lambda r: not (r.startswith(('_', '.', 'contenu/')) or r.endswith(('.py', '.md', '.json', '.txt.bak'))) or r == 'robots.txt'

def copie(dest, sans_pdf=False):
    if os.path.exists(dest): shutil.rmtree(dest)
    for f in glob.glob(SRC + '/**/*', recursive=True):
        r = os.path.relpath(f, SRC)
        if os.path.isdir(f) or not PUBLIC(r) or any(p.startswith(('_', '.')) for p in r.split('/')): continue
        if sans_pdf and r.startswith('sites/') and r.lower().endswith('.pdf'): continue
        os.makedirs(os.path.dirname(os.path.join(dest, r)), exist_ok=True)
        shutil.copy2(f, os.path.join(dest, r))

if CI:
    dest = os.path.join(SRC, sys.argv[1]); copie(dest); open(os.path.join(dest, '.nojekyll'), 'w').close()
    print(sum(len(fs) for _, _, fs in os.walk(dest)), 'fichiers dans', sys.argv[1]); sys.exit(0)
copie(OUT + '/github')
open(OUT + '/github/.nojekyll', 'w').close()

copie(OUT + '/apercu', sans_pdf=True)
A = OUT + '/apercu'
for f in glob.glob(A + '/**/*.html', recursive=True):
    r = os.path.relpath(f, A)
    base = '/' + (r[:-5] if r != 'index.html' else '')
    s = open(f, encoding='utf-8').read()
    def lien(m):
        u, reste = m.group(2), m.group(3) or ''
        if not u or re.match(r'(https?:|mailto:|tel:|data:|javascript:|#)', u) or '.' in u.rsplit('/', 1)[-1]: return m.group(0)
        cible = urllib.parse.urlsplit(urllib.parse.urljoin('http://x' + base, u)).path.lstrip('/')
        if cible and os.path.isfile(os.path.join(A, urllib.parse.unquote(cible) + '.html')):
            return f'{m.group(1)}{u}.html{reste}"'
        return m.group(0)
    s = re.sub(r'((?:href|action)=")([^"#?]*)([#?][^"]*)?"', lien, s)
    s = re.sub(r'(<meta http-equiv="refresh" content="0; url=)([^"]+)"', lambda m: f'{m.group(1)}{m.group(2)}.html"', s)
    s = re.sub(r'location\.replace\("([^"]+)"', lambda m: f'location.replace("{m.group(1)}.html"', s)
    open(f, 'w', encoding='utf-8').write(s)
# résultats de recherche (liens construits en JavaScript)
js = A + '/assets/js/recherche.js'
_t = open(js).read()
open(js, 'w').write(_t.replace("'<a href=\"' + p.u + '\">'", "'<a href=\"' + p.u + '.html\">'"))
for d in ('github', 'apercu'):
    n = sum(len(fs) for _, _, fs in os.walk(OUT + '/' + d))
    print(d, n, 'fichiers')
