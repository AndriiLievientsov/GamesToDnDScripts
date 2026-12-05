"""Найти на вики карты для мест, у которых в атласе карты нет.

    python find_wiki_maps.py <папка для результата> [--ids id1 id2 ...] [--types city town ...]
                             [--wiki fr|bg] [--limit 40] [--min 700]

По умолчанию берёт метки атласа (data/locations.geojson) типов city, town, fortress, dungeon,
к которым не привязана ни одна карта. Для каждого места ищет в пространстве файлов вики
«<английское название> map», оставляет картинки не меньше --min px по большей стороне,
в названии которых есть слово из названия места, и скачивает их в <папка>/<id места>/.

Результат:
    <папка>/sheet-NN.jpg  — листы с миниатюрами (номер кандидата, id места, размер) — их смотрит Claude;
    <папка>/maps.csv      — черновик таблицы для import_maps.py: по строке на кандидата.
Ненужные строки из maps.csv удаляются (или правятся title_ru/id), потом:
    python import_maps.py <папка>/maps.csv
"""
import os, sys, re, csv, json, time, argparse, urllib.request, urllib.parse
from PIL import Image, ImageDraw, ImageFont
import atlas

Image.MAX_IMAGE_PIXELS = None
WIKI = {'fr': 'https://forgottenrealms.fandom.com', 'bg': 'https://baldursgate.fandom.com'}
NAME = {'fr': 'Forgotten Realms Wiki', 'bg': 'Baldur\'s Gate Wiki'}
UA = {'User-Agent': 'toril-atlas-map-finder/1.0 (personal project)'}
STOP = {'the', 'of', 'and', 'map', 'a', 'de', 'la'}


def api(base, **q):
    q.update(format='json', formatversion=2)
    url = base + '/api.php?' + urllib.parse.urlencode(q)
    for i in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))
        except Exception as e:
            err = e
            time.sleep(2 * (i + 1))
    raise err


def words(s):
    return {w for w in re.findall(r'[a-z]+', s.lower()) if len(w) > 2 and w not in STOP}


def page_images(base, name):
    """Картинки со страницы места (точное название, с переадресацией): карты областей игр (ARxxxx) и файлы со словом map."""
    res = api(base, action='query', titles=name, redirects=1, prop='images', imlimit=100)
    out = []
    for pg in res.get('query', {}).get('pages', []):
        for im in pg.get('images', []):
            t = im['title']
            if re.search(r'\.(jpe?g|png|webp)$', t, re.I) and re.search(r'\bAR\d{4}|map', t, re.I) \
                    and not re.search(r'icon|portrait|notes|actors|positions|containers|traps?', t, re.I):
                out.append(t)
    return out


def candidates(base, name, min_side, strict=False, page=False):
    if page:
        titles = page_images(base, name)
    else:
        res = api(base, action='query', list='search', srnamespace=6, srlimit=20, srsearch=f'{name} map')
        titles = [r['title'] for r in res.get('query', {}).get('search', [])]
        need = words(name)
        titles = [t for t in titles if (need <= words(t) if strict else need & words(t)) and re.search(r'\.(jpe?g|png|webp)$', t, re.I)]
    titles = titles[:40]
    if not titles:
        return []
    info = api(base, action='query', prop='imageinfo', iiprop='url|size|mime', titles='|'.join(titles))
    out = []
    for pg in info.get('query', {}).get('pages', []):
        ii = (pg.get('imageinfo') or [{}])[0]
        if max(ii.get('width', 0), ii.get('height', 0)) >= min_side:
            out.append((pg['title'], ii['url'], ii['width'], ii['height']))
    return out


def sheet(items, path, cell=300):
    cols = 4
    rows = (len(items) + cols - 1) // cols
    img = Image.new('RGB', (cols * cell, rows * (cell + 40)), 'white')
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype('arial.ttf', 14)
    except OSError:
        font = ImageFont.load_default()
    for i, (n, pid, f, w, h) in enumerate(items):
        x, y = (i % cols) * cell, (i // cols) * (cell + 40)
        try:
            t = Image.open(f).convert('RGB')
            t.thumbnail((cell - 8, cell - 8))
            img.paste(t, (x + 4, y + 4))
        except Exception:
            d.text((x + 10, y + 100), 'не открылась', fill='red', font=font)
        d.text((x + 4, y + cell + 2), f'#{n} {pid}', fill='black', font=font)
        d.text((x + 4, y + cell + 20), f'{w}×{h}', fill='gray', font=font)
    img.save(path, quality=80)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--ids', nargs='*')
    ap.add_argument('--types', nargs='*', default=['city', 'town', 'fortress', 'dungeon'])
    ap.add_argument('--wiki', default='fr', choices=WIKI)
    ap.add_argument('--limit', type=int, default=40, help='сколько мест обработать')
    ap.add_argument('--min', type=int, default=700)
    ap.add_argument('--source', default='atlas', choices=['atlas', 'te'], help='метки атласа или места Toril Explorer и Подземья')
    ap.add_argument('--page', action='store_true', help='брать картинки со страницы места (для Baldur\'s Gate Wiki: карты ARxxxx)')
    ap.add_argument('--strict', action='store_true', help='в названии файла должны быть все слова названия места')
    a = ap.parse_args()

    known = atlas.places()
    all_maps = atlas.read_json('data/maps.json')
    mapped = {l for m in all_maps for l in m.get('locations', [])}
    used = ' '.join(m.get('source', '') for m in all_maps)
    if a.ids:
        todo = [i for i in a.ids if i in known]
    else:
        files = {'atlas': ('data/locations.geojson',), 'te': ('data/explorer.geojson', 'data/underdark.geojson')}[a.source]
        todo = [i for i, pr in known.items() if pr['_file'] in files
                and pr.get('type') in a.types and i not in mapped]
    todo = todo[:a.limit]
    os.makedirs(a.out, exist_ok=True)
    base = WIKI[a.wiki]
    rows, items, n = [], [], 0
    for pid in todo:
        pr = known[pid]
        try:
            cand = candidates(base, pr['name_en'], a.min, a.strict, a.page)
        except Exception as e:
            print(f'{pid}: ошибка запроса {e}')
            continue
        print(f'{pid} ({pr["name_en"]}): {len(cand)}')
        cand = [c for c in cand if c[0].split(':', 1)[-1] not in used]   # файл уже в атласе
        for k, (title, url, w, h) in enumerate(cand, 1):
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1] or '.jpg'
            d = os.path.join(a.out, pid)
            os.makedirs(d, exist_ok=True)
            f = os.path.join(d, f'{k}{ext.lower()}')
            if not os.path.isfile(f):
                try:
                    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
                    open(f, 'wb').write(data)
                except Exception as e:
                    print(f'   не скачан {title}: {e}')
                    continue
            n += 1
            items.append((n, pid, f, w, h))
            fname = title.split(':', 1)[-1]
            rows.append({'n': n, 'file': os.path.abspath(f), 'id': pid if k == 1 else f'{pid}-{k}',
                         'title_ru': pr.get('name_ru') or pr['name_en'], 'locations': pid, 'region': '',
                         'source': f'{NAME[a.wiki]}, файл «{fname}» ({base}/wiki/{urllib.parse.quote(title.replace(" ", "_"), safe=":'(),")})',
                         'scale': ''})
        time.sleep(0.5)
    for i in range(0, len(items), 16):
        sheet(items[i:i + 16], os.path.join(a.out, f'sheet-{i // 16 + 1:02}.jpg'))
    with open(os.path.join(a.out, 'maps.csv'), 'w', encoding='utf-8', newline='') as fh:
        wr = csv.DictWriter(fh, ['n', 'file', 'id', 'title_ru', 'locations', 'region', 'source', 'scale'])
        wr.writeheader()
        wr.writerows(rows)
    print(f'Мест: {len(todo)}, кандидатов: {len(rows)}; листы и maps.csv — в {a.out}')


if __name__ == '__main__':
    main()
