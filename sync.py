import json, pathlib, requests
ids = '6824284674,6825970157,6761932889,6828155925,6831335735,6832349854'
out = {}
for lang in ['tr_tr', 'en_us']:
    r = requests.get('https://itunes.apple.com/lookup', params={'id': ids, 'country': 'tr', 'lang': lang}, timeout=30)
    out[lang] = {str(x['trackId']): {'name': x.get('trackName'), 'description': x.get('description'), 'genres': x.get('genres')} for x in r.json().get('results', [])}
p = pathlib.Path('site-sync'); p.mkdir(exist_ok=True)
(p / 'lang.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
print({k: len(v) for k, v in out.items()})
