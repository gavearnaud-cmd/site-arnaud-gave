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

tpl, f_site, f_sdos, f_ev, f_art, f_w, out = sys.argv[1:8]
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
 'profil': {k: W.get(k, '') for k in ['nom', 'accroche', 'intro', 'photo', 'mandat', 'mandatCourt', 'groupe', 'sujets', 'qui', 'email', 'groupeEmail']}
           | {'x': handle(W.get('x')), 'instagram': handle(W.get('instagram')), 'linkedin': https(W.get('linkedin'))},
 'formEndpoint': https((W.get('formEndpoint') or '').strip()), 'instaEmbed': W.get('instaEmbed') or '',
 'actu': [{'id': x['id'], 'type': x['type'], 'date': x.get('date', ''), 'titre': x.get('titre', ''), 'resume': x.get('resume', ''), 'href': x.get('lien', '')} for x in pub],
 'interventions': {x['id']: {'titre': x.get('titre', ''), 'objet': x.get('objet', ''), 'video': x.get('video', ''), 'texte': x.get('texte', ''), 'zone': x.get('zone', '')} for x in pub if x['type'] == 'Intervention'},
 'articles': [{'id': a['id'], 'titre': a.get('titre', ''), 'rubrique': a.get('rubrique', ''), 'chapo': a.get('chapo', ''), 'corps': a.get('corps', ''), 'image': a.get('image', ''), 'imageAlt': a.get('imageAlt', ''), 'date': a.get('date', ''), 'une': bool(a.get('une')), 'minutes': max(1, round(words(a.get('corps')) / 200))}
              for a in sorted([a for a in arts if a.get('statut') == 'Publié'], key=lambda a: a.get('date') or '', reverse=True)],
 'dossiers': [{'titre': d['titre'], 'zone': zone(d.get('quartiers')), 'quartiers': d.get('quartiers') or SQ, 'statut': d.get('statut', ''), 'texte': d.get('texte', ''), 'etape': d.get('etape', '')}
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
open(out, 'w', encoding='utf-8').write(t.replace('__SITE_DATA__', js))
print(f"{len(data['actu'])} actu, {len(data['articles'])} décryptages, {len(data['dossiers'])} dossiers, {len(data['agenda'])} agenda")
