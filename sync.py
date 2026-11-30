# Tek seferlik: herkese açık App Store verisi (lookup + yorum RSS) -> site-sync/
import json, os, time, pathlib, datetime as dt, requests
DEV = '1831855340'
KNOWN = set(os.environ['KNOWN_IDS'].split(','))
CC = ['tr','us','gb','de','fr','nl','it','es','at','ch','be','se','no','dk','fi','pl','ie','pt','gr','ca','au','nz','az','ru','ua','kz','ae','sa','qa','kw','eg','jp','kr','tw','hk','sg','in','id','my','th','ph','vn','br','mx','ar','cl','co','za','il','ro','cz','hu','bg','cn']
OUT = pathlib.Path('site-sync'); (OUT/'media').mkdir(parents=True, exist_ok=True)
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0'
def get(url, **p):
    for i in range(2):
        try:
            r = S.get(url, params=p, timeout=10)
            if r.status_code == 200: return r
            if r.status_code == 404: return None
        except Exception: pass
        time.sleep(1)
    return None
apps = {}
for cc in CC:
    r = get('https://itunes.apple.com/lookup', id=DEV, entity='software', country=cc, limit=200)
    for it in (r.json().get('results', []) if r else []):
        if it.get('wrapperType') != 'software': continue
        a = apps.setdefault(str(it['trackId']), {'id': str(it['trackId']), 'ratings': {}, 'countries': []})
        a['countries'].append(cc)
        if it.get('userRatingCount'): a['ratings'][cc] = {'avg': it['averageUserRating'], 'count': it['userRatingCount']}
        if cc in ('tr','us'): a[f'lookup_{cc}'] = it
        a.setdefault('bundleId', it.get('bundleId')); a.setdefault('any', it)
    time.sleep(0.3)
reviews = []
for aid, a in apps.items():
    for cc in sorted(set(['tr','us']) | set(a['ratings'])):
        r = get(f'https://itunes.apple.com/{cc}/rss/customerreviews/page=1/id={aid}/sortby=mostrecent/json')
        try: ents = r.json()['feed'].get('entry') if r else None
        except Exception: ents = None
        if not ents: continue
        if isinstance(ents, dict): ents = [ents]
        for e in ents:
            if 'im:rating' not in e: continue
            reviews.append({'appId': aid, 'territory': cc.upper(), 'rating': int(e['im:rating']['label']), 'title': e['title']['label'],
                            'body': e['content']['label'], 'reviewer': e['author']['name']['label'], 'date': e['updated']['label'][:10], 'version': e.get('im:version',{}).get('label')})
        time.sleep(0.1)
    r = get('https://play.google.com/store/apps/details', id=a['bundleId'], hl='tr')
    a['play_live'] = bool(r)
    if aid not in KNOWN:
        base = a.get('lookup_tr') or a.get('lookup_us') or a['any']
        d = OUT/'media'/aid; d.mkdir(parents=True, exist_ok=True)
        items = [('icon.png', base.get('artworkUrl512'))] + [(f'{i}.png', u) for i, u in enumerate(base.get('screenshotUrls') or [], 1)] + [(f'ipad-{i}.png', u) for i, u in enumerate(base.get('ipadScreenshotUrls') or [], 1)]
        for name, url in items:
            if url:
                rr = get(url)
                if rr: (d/name).write_bytes(rr.content)
    a.pop('any', None)
    print(aid, (a.get('lookup_tr') or a.get('lookup_us') or {}).get('trackName'), 'NEW' if aid not in KNOWN else '', 'play' if a['play_live'] else '', len(a['countries']), flush=True)
(OUT/'dump.json').write_text(json.dumps({'fetchedAt': dt.datetime.utcnow().isoformat()+'Z', 'apps': apps, 'reviews': reviews}, ensure_ascii=False, indent=1))
