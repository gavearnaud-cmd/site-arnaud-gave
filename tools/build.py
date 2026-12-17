"""Fabrique index.html à partir du modèle du portail et des données exportées.

Usage : python3 -I tools/build.py TEMPLATE SITE SDOS SITEEVTS ARTICLES SITEWEB SORTIE
Chaque fichier de données contient un document JSON par ligne (export de la base du portail).
Même logique que buildSite() dans le portail « Mandat 7e ».
"""
import json, re, sys, datetime

def load(path):
    out = []
    for line in open(path, encoding='utf-8'):
        i = line.find('{')
        if i < 0:
            continue
        try:
            o = json.loads(line[i:])
        except ValueError:
            continue
        out.append(o.get('data', o))
    return out

import os
safe = lambda i: re.sub(r'[^A-Za-z0-9_-]', '', str(i or ''))
def pdf_ids(site, sdos):
    ids = [safe((x.get('pdf') or {}).get('id')) for x in site if x.get('statut') == 'Publié']
    for d in sdos:
        if d.get('visible') is not False:
            ids += [safe(m) for m in re.findall(r'pdf:([A-Za-z0-9_-]+)', d.get('etapes') or '')]
    return sorted(set(i for i in ids if i))
if sys.argv[1] == '--pdfs':
    # Usage : build.py --pdfs SITE SDOS DEPOT -> identifiants des PDF à télécharger dans DEPOT/docs/
    s_, d_, repo = load(sys.argv[2]), load(sys.argv[3]), sys.argv[4]
    for i in pdf_ids(s_, d_):
        if not os.path.exists(os.path.join(repo, 'docs', i + '.pdf')):
            print(i)
    sys.exit(0)
tpl, f_site, f_sdos, f_ev, f_art, f_w, out = sys.argv[1:8]
DOCS = os.path.join(os.path.dirname(os.path.abspath(out)), 'docs')
def pdfhref(i):
    i = safe(i)
    if i and os.path.exists(os.path.join(DOCS, i + '.pdf')):
        return 'docs/' + i + '.pdf'
    if i:
        print('PDF absent du dépôt, lien non affiché :', i)
    return ''
def etapes(t):
    return re.sub(r'pdf:([A-Za-z0-9_-]+)', lambda m: pdfhref(m.group(1)), t or '')
site, sdos, ev, arts, W = load(f_site), load(f_sdos), load(f_ev), load(f_art), (load(f_w) or [{}])[0]
SQ = ['Guillotière', 'Jean Macé', 'Gerland']
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).date().isoformat()
zone = lambda q: 'Tout le 7e' if (not q or all(x in q for x in SQ)) else ' · '.join(q)
handle = lambda s: re.sub(r'/.*$', '', re.sub(r'^@', '', re.sub(r'^https?://(www\.)?(x|twitter|instagram)\.com/', '', str(s or '').strip(), flags=re.I)))
lines = lambda t: [x.strip() for x in str(t or '').split('\n') if x.strip()]
https = lambda u: u if re.match(r'^https://', u or '') else ''
words = lambda t: len(str(t or '').split())
pub = sorted([x for x in site if x.get('statut') == 'Publié'], key=lambda x: x.get('date') or '', reverse=True)
data = {
 'generated': datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'profil': {k: W.get(k, '') for k in ['nom', 'accroche', 'intro', 'photo', 'mandat', 'mandatCourt', 'groupe', 'sujets', 'qui', 'election', 'email', 'groupeEmail']}
           | {'x': handle(W.get('x')), 'instagram': handle(W.get('instagram')), 'linkedin': https(W.get('linkedin'))},
 'formEndpoint': https((W.get('formEndpoint') or '').strip()), 'instaEmbed': W.get('instaEmbed') or '', 'xEmbed': W.get('xEmbed') or '',
 'actu': [{'id': x['id'], 'type': x['type'], 'date': x.get('date', ''), 'titre': x.get('titre', ''), 'resume': x.get('resume', ''), 'href': x.get('lien') or pdfhref((x.get('pdf') or {}).get('id'))} for x in pub],
 'interventions': {x['id']: {'titre': x.get('titre', ''), 'objet': x.get('objet', ''), 'video': x.get('video', ''), 'texte': x.get('texte', ''), 'zone': x.get('zone', '')} for x in pub if x['type'] == 'Intervention'},
 'articles': [{'id': a['id'], 'titre': a.get('titre', ''), 'rubrique': a.get('rubrique', ''), 'chapo': a.get('chapo', ''), 'corps': a.get('corps', ''), 'image': a.get('image', ''), 'imageAlt': a.get('imageAlt', ''), 'date': a.get('date', ''), 'une': bool(a.get('une')), 'minutes': max(1, round(words(a.get('corps')) / 200))}
              for a in sorted([a for a in arts if a.get('statut') == 'Publié'], key=lambda a: a.get('date') or '', reverse=True)],
 'dossiers': [{'titre': d['titre'], 'zone': zone(d.get('quartiers')), 'quartiers': d.get('quartiers') or SQ, 'statut': d.get('statut', ''), 'texte': d.get('texte', ''), 'etape': d.get('etape', ''), 'id': d.get('id', ''), 'desc': d.get('desc', ''), 'liens': d.get('liens') or [], 'etapes': etapes(d.get('etapes'))}
              for d in sorted([d for d in sdos if d.get('visible') is not False], key=lambda d: d.get('ordre', 99))],
 'agenda': [{'titre': e['titre'], 'date': e['date'], 'heure': e.get('heure', ''), 'lieu': e.get('lieu', ''), 'type': e.get('type', '')}
            for e in sorted([e for e in ev if e.get('date', '') >= today], key=lambda e: e['date'] + e.get('heure', ''))],
 'avis': {'question': W['avisQuestion'].strip(), 'contexte': W.get('avisContexte', ''), 'options': lines(W.get('avisOptions'))} if (W.get('avisQuestion') or '').strip() else None,
 'liens': [{'t': (l.split('|') + [''])[0].strip(), 'u': https((l.split('|') + [''])[1].strip())} for l in lines(W.get('liens'))],
 'mentions': {'hebergeur': W.get('hebergeur', ''), 'duree': W.get('duree', '')},
}
js = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
t = open(tpl, encoding='utf-8').read()
assert t.count('__SITE_DATA__') == 1, 'modèle inattendu'
# Ajustements propres au site public (le modèle du portail reste inchangé).
# Décryptages plus compacts sur la page principale : vignette à gauche, titre plus petit, chapô sur 3 lignes.
CSS = ('<style id="site-overrides">'
       '#decryptages .une{flex-basis:360px;padding:20px;display:grid;grid-template-columns:180px 1fr;column-gap:20px;row-gap:6px;align-content:start}'
       '#decryptages .une:not(:has(.img)){display:flex}'
       '#decryptages .une .img{grid-row:1/span 4;margin:0;aspect-ratio:4/3;align-self:start}'
       '#decryptages .une b{font-size:19px}'
       '#decryptages .une>span:not(.k):not(.img){font-size:14px;line-height:1.5;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}'
       '@media(max-width:560px){#decryptages .une{grid-template-columns:1fr}#decryptages .une .img{grid-row:auto;aspect-ratio:16/9}}'
       '</style>')
t = t.replace('</head>', CSS + '</head>', 1) if '</head>' in t else CSS + t
# Menu sans « Accueil » : c'est le clic sur le nom, en haut, qui ramène au début de la page.
old = "['accueil','Accueil','home',1],"
if t.count(old) == 1:
    t = t.replace(old, '')
else:
    print('Attention : « Accueil » non retiré du menu (modèle modifié)')
open(out, 'w', encoding='utf-8').write(t.replace('__SITE_DATA__', js))
print(f"{len(data['actu'])} actu, {len(data['articles'])} décryptages, {len(data['dossiers'])} dossiers, {len(data['agenda'])} agenda")
