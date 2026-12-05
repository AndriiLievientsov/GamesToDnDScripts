"""Ссылки на русские (и украинские) вики для всех мест атласа: меток, мест Toril Explorer и Подземья.

    python wiki_ru.py <отчёт.json> [--apply]

Для мест без wiki_ru проверяются точные заголовки (русское название и варианты из словаря) пачками по 50:
  1. forgottenrealms.fandom.com/ru — принимается сразу;
  2. rpg.fandom.com/ru, dnd.fandom.com/ru, ru.wikipedia.org — только если в категориях страницы есть
     Forgotten Realms / Забытые королевства / Фаэрун (иначе это омоним);
у найденной статьи Википедии берётся и межъязыковая ссылка на uk.wikipedia (→ wiki_uk).
Перенаправления разрешаются; страницы-неоднозначности отбрасываются.
Без --apply только пишется отчёт; с --apply — wiki_ru / wiki_uk в данные (через формат set_desc.py).
"""
import sys, json, re, csv, time, argparse, urllib.request, urllib.parse
import atlas

UA = {'User-Agent': 'toril-atlas-wiki/1.0 (personal fan map)'}
FR_RU = 'https://forgottenrealms.fandom.com/ru'
OTHER = ['https://rpg.fandom.com/ru', 'https://dnd.fandom.com/ru']
WP_RU = 'https://ru.wikipedia.org'
TOPIC = re.compile(r'forgotten realms|забыт\w* королевств|фаэрун|фейрун|подземь|dungeons|d&d|днд', re.I)


def api(base, **q):
    q.update(format='json', formatversion=2)
    path = '/w/api.php' if 'wikipedia' in base else '/api.php'
    url = base + path + '?' + urllib.parse.urlencode(q)
    for i in range(6):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40))
        except Exception as e:
            err = e; time.sleep(10 * (i + 1) if '429' in str(e) else 2 * (i + 1))
    raise err


def page_url(base, title):
    return base + ('/wiki/' if True else '') + urllib.parse.quote(title.replace(' ', '_'), safe="()'")


def check(base, titles, need_topic):
    """{исходный заголовок: (итоговый заголовок, uk-заголовок|None)} для существующих страниц."""
    out = {}
    for i in range(0, len(titles), 50):
        chunk = titles[i:i + 50]
        q = dict(action='query', titles='|'.join(chunk), redirects=1, prop='categories|pageprops', cllimit=500, ppprop='disambiguation')
        if 'wikipedia' in base:
            q.update(prop='categories|pageprops|langlinks', lllang='uk')
        r = api(base, **q).get('query', {})
        back = {}
        for m in r.get('normalized', []) + r.get('redirects', []):
            back[m['to']] = back.get(m['from'], m['from'])
        for p in r.get('pages', []):
            if p.get('missing') or p.get('invalid') or 'disambiguation' in (p.get('pageprops') or {}):
                continue
            cats = ' '.join(c['title'] for c in p.get('categories', []))
            if need_topic and not TOPIC.search(cats):
                continue
            src = back.get(p['title'], p['title'])
            uk = (p.get('langlinks') or [{}])[0].get('title')
            out[src] = (p['title'], uk)
        time.sleep(1.5)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('report')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    known = atlas.places()
    gl = {r['name_en']: r for r in csv.DictReader(open(atlas.p('data/glossary.csv'), encoding='utf-8'))}
    names = {}
    for pid, pr in known.items():
        if pr.get('wiki_ru') or not pr.get('name_ru'):
            continue
        vs = [pr['name_ru']] + [v.strip() for v in re.split(r'[;|/]', (gl.get(pr.get('name_en') or '', {}) or {}).get('variants_seen') or '')
                                if re.search('[а-яё]', v, re.I)]
        names[pid] = [v.strip('«» ') for v in vs if v.strip()]
    titles = sorted({t for v in names.values() for t in v})
    print(f'мест без wiki_ru: {len(names)}, заголовков к проверке: {len(titles)}')
    found = {}
    for base, need in [(FR_RU, False)] + [(b, True) for b in OTHER] + [(WP_RU, True)]:
        cache = f'{a.report}.{urllib.parse.urlparse(base).netloc}.json'
        try:
            hits = {k: tuple(v) for k, v in json.load(open(cache, encoding='utf-8')).items()}
        except OSError:
            hits = check(base, titles, need)
            json.dump(hits, open(cache, 'w', encoding='utf-8'), ensure_ascii=False)
        print(f'{base}: {len(hits)}')
        for pid, vs in names.items():
            if pid in found:
                continue
            for t in vs:
                if t in hits:
                    title, uk = hits[t]
                    found[pid] = {'wiki_ru': page_url(base, title), 'title': title, 'via': t,
                                  'wiki_uk': page_url('https://uk.wikipedia.org', uk) if uk else None}
                    break
    json.dump(found, open(a.report, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'найдено: {len(found)} → {a.report}')
    if a.apply:
        import subprocess, os
        todo = {pid: {'wiki_ru': f['wiki_ru'], 'wiki_uk': f['wiki_uk']} for pid, f in found.items()}
        apply_links(todo)


def apply_links(todo):
    """Записать wiki_ru / wiki_uk, сохранив формат файлов (как set_desc.py)."""
    sys.path.insert(0, atlas.p('scripts'))
    done = set()
    for rel in ('data/explorer.geojson', 'data/underdark.geojson'):
        lines = open(atlas.p(rel), encoding='utf-8').read().split('\n')
        for i, line in enumerate(lines):
            if not line.startswith('{"type":"Feature"'):
                continue
            comma = line.endswith(',')
            f = json.loads(line[:-1] if comma else line)
            pid = f['properties'].get('id')
            if pid in todo:
                f['properties']['wiki_ru'] = todo[pid]['wiki_ru']
                if todo[pid]['wiki_uk']:
                    f['properties']['wiki_uk'] = todo[pid]['wiki_uk']
                lines[i] = json.dumps(f, ensure_ascii=False, separators=(',', ':')) + (',' if comma else '')
                done.add(pid)
        open(atlas.p(rel), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    from datafile import load_locations, save_locations
    fc = load_locations(atlas.p('data/locations.geojson'))
    for f in fc['features']:
        pid = f['properties']['id']
        if pid in todo:
            f['properties']['wiki_ru'] = todo[pid]['wiki_ru']
            if todo[pid]['wiki_uk']:
                f['properties']['wiki_uk'] = todo[pid]['wiki_uk']
            done.add(pid)
    save_locations(fc, atlas.p('data/locations.geojson'))
    print(f'записано: {len(done)}')


if __name__ == '__main__':
    main()
