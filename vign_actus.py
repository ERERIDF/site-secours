#!/usr/bin/env python3
"""Vignettes des actualités (assets/img/vign-actus/<slug>.jpg, 400x160, format 5:2 des bandeaux).
- visuel existant de l'actualité : bandeau réduit ;
- programme en PDF : couverture posée sur le dégradé de la charte ;
- sinon : dégradé de la charte + pictogramme selon le sujet (colloque, parution, podcast, replay, vie de l'Espace éthique)."""
import os, hashlib, unicodedata
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'assets', 'img', 'vign-actus')
W, H = 400, 160
S = 4  # suréchantillonnage pour des traits nets

# Visuels existants qui correspondent au même sujet que l'actualité
REELS = {
    'actualites/etats-generaux-de-la-bioethique-2026-un-mini-site-dedie-pour-suivre-et-participer': 'egb-2026.jpg',
    'actualites/colloque-garantir-les-droits-en-psychiatrie-les-enjeux-de-la-judiciarisation-des-soins': 'dossier-edgar.jpg',
    'actualites/journee-detude-la-souffrance-et-la-douleur': 'dossier-douleur.jpg',
}
# Programmes en PDF correspondant à l'actualité
COUVERTURES = {
    'actualites/les-ateliers-thematiques-de-lobservatoire-de-lespace-ethiqueidf-20232024': 'les_ateliers_thematiques_de_lespace_ethique_-_20232024.pdf',
    'actualites/les-ateliers-thematiques-de-lobservatoire-de-lespace-ethique-idf-20242025': 'ateliers_observatoire_def_20242025.pdf',
}

def norm(s):
    return unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()

def picto_pour(titre, typ):
    t = norm(titre)
    if 'podcast' in t: return 'micro'
    if 'replay' in t or 'video' in t or 'film' in t: return 'play'
    if typ == 'Parution': return 'livre'
    if typ.startswith('Actualit'): return 'fleche'
    return 'bulles'

PALETTES = {  # tons de la charte, un par type d'actualité
    'Rencontres et colloques': ((0x7a, 0x09, 0x70), (0xc8, 0x28, 0x6e), (0xf5, 0x47, 0x6f)),
    'Parution': ((0x37, 0x41, 0x45), (0x6a, 0x16, 0x62), (0xb0, 0x22, 0x6e)),
    'Actualite': ((0x5b, 0x0d, 0x55), (0x8a, 0x1f, 0x70), (0xd8, 0x3a, 0x74)),
}
POLICE = os.path.join(ROOT, '_outils', 'montserrat-700.ttf')

def fond(graine, typ='Rencontres et colloques', annee=None):
    import numpy as np
    w, h = W * S, H * S
    a, b, c = [np.array(x, float) for x in PALETTES.get(typ, PALETTES['Actualite'] if typ.startswith('Actualit') else PALETTES['Rencontres et colloques'])]
    yy, xx = np.mgrid[0:h, 0:w]
    t = (xx / w * 0.75 + yy / h * 0.25)
    t = t[..., None]
    col = np.where(t < .55, a + (b - a) * (t / .55), b + (c - b) * ((t - .55) / .45))
    im = Image.fromarray(col.astype('uint8'), 'RGB').convert('RGBA')
    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    hsh = int(hashlib.md5(graine.encode()).hexdigest(), 16)
    cx = w * (0.55 + (hsh % 35) / 100); cy = h * (0.1 + (hsh // 35 % 80) / 100)
    r = h * 0.85; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 20))
    r2 = h * 0.55; d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=(255, 255, 255, 34), width=3 * S)
    if annee and os.path.exists(POLICE):
        from PIL import ImageFont
        fnt = ImageFont.truetype(POLICE, int(h * 0.42))
        d.text((w * 0.06, h * 0.5), annee, font=fnt, fill=(255, 255, 255, 46), anchor='lm')
    return Image.alpha_composite(im, ov)

B = (255, 255, 255, 255); M = (176, 24, 112, 255)

def dessine(im, picto):
    d = ImageDraw.Draw(im); k = S * 0.55
    cx, cy = W * S * 0.72, H * S * 0.5
    p = lambda x, y: (cx + x * k, cy + y * k)
    L = int(10 * k)
    if picto == 'bulles':
        d.rounded_rectangle([*p(-92, -80), *p(30, -6)], radius=22 * k, fill=B); d.polygon([p(-62, -10), p(-74, 20), p(-38, -10)], fill=B)
        d.rounded_rectangle([*p(-30, 6), *p(92, 80)], radius=22 * k, outline=B, width=L); d.polygon([p(40, 76), p(70, 104), p(64, 76)], fill=B)
        for i in range(3):
            x, y = p(5 + i * 25, 43); d.ellipse([x - 7 * k, y - 7 * k, x + 7 * k, y + 7 * k], fill=B)
            x, y = p(-62 + i * 25, -43); d.ellipse([x - 7 * k, y - 7 * k, x + 7 * k, y + 7 * k], fill=M)
    elif picto == 'livre':
        d.polygon([p(0, -50), p(-92, -70), p(-92, 62), p(0, 82)], fill=B)
        d.polygon([p(0, -50), p(92, -70), p(92, 62), p(0, 82)], outline=B, width=L)
        for i in range(4): d.line([p(18, -36 + i * 24), p(76, -48 + i * 24)], fill=B, width=int(5 * k))
        for i in range(4): d.line([p(-76, -48 + i * 24), p(-18, -36 + i * 24)], fill=M, width=int(5 * k))
    elif picto == 'micro':
        d.rounded_rectangle([*p(-30, -90), *p(30, 20)], radius=30 * k, fill=B)
        d.arc([*p(-56, -40), *p(56, 52)], 0, 180, fill=B, width=L)
        d.line([p(0, 52), p(0, 84)], fill=B, width=L); d.line([p(-34, 86), p(34, 86)], fill=B, width=L)
        for i in range(3): d.line([p(-14, -60 + i * 22), p(14, -60 + i * 22)], fill=M, width=int(5 * k))
    elif picto == 'play':
        d.ellipse([*p(-82, -82), *p(82, 82)], outline=B, width=L)
        d.polygon([p(-24, -44), p(-24, 44), p(48, 0)], fill=B)
    else:  # flèche de l'Espace éthique
        d.line([p(-80, 0), p(60, 0)], fill=B, width=int(16 * k))
        d.polygon([p(30, -46), p(90, 0), p(30, 46)], fill=B)
    return im

def couverture_sur_fond(pdf, graine, typ, annee):
    import pymupdf
    im = fond(graine, typ, annee)
    pg = pymupdf.open(pdf)[0]
    hcible = int(H * S * 0.82)
    z = hcible / pg.rect.height
    pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z))
    cov = Image.frombytes('RGB', (pix.width, pix.height), pix.samples).convert('RGBA').rotate(4, expand=True, resample=Image.BICUBIC)
    ombre = Image.new('RGBA', cov.size, (0, 0, 0, 0)); ImageDraw.Draw(ombre).rectangle([10, 14, cov.width - 6, cov.height - 2], fill=(40, 0, 40, 110))
    ombre = ombre.filter(ImageFilter.GaussianBlur(12))
    x = int(W * S * 0.70 - cov.width / 2); y = int((H * S - cov.height) / 2)
    im.alpha_composite(ombre, (x + 8, y + 10)); im.alpha_composite(cov, (x, y))
    return im

def vignette(path, titre, typ, image=None, annee=None):
    os.makedirs(OUT, exist_ok=True)
    slug = path.split('/')[-1]
    dst = os.path.join(OUT, slug + '.jpg')
    rel = 'assets/img/vign-actus/' + slug + '.jpg'
    if os.path.exists(dst): return rel
    image = image or REELS.get(path)
    if image:
        im = Image.open(os.path.join(ROOT, 'assets', 'img', image)).convert('RGB')
        if abs(im.width / im.height - W / H) > .01:
            nh = int(im.width * H / W); y = max(0, (im.height - nh) // 2); im = im.crop((0, y, im.width, y + nh))
        im.resize((W, H), Image.LANCZOS).save(dst, quality=84, optimize=True, progressive=True)
    elif path in COUVERTURES:
        couverture_sur_fond(os.path.join(ROOT, 'sites', 'default', 'files', COUVERTURES[path]), path, typ, annee).convert('RGB').resize((W, H), Image.LANCZOS).save(dst, quality=84, optimize=True, progressive=True)
    else:
        dessine(fond(path, typ, annee), picto_pour(titre, typ)).convert('RGB').resize((W, H), Image.LANCZOS).save(dst, quality=84, optimize=True, progressive=True)
    return rel
