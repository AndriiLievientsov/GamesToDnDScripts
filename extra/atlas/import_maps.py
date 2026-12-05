"""Добавить карты в атлас по таблице.

    python import_maps.py <таблица.csv> [--dry-run] [--replace] [--max 12000]

Таблица (UTF-8, первая строка — заголовки):
    file      — путь к картинке (jpg/png/webp)
    id        — id карты (латиница, через дефис), обычно <место>-<книга>[-players]
    title_ru  — название в атласе
    locations — id мест через пробел или «;» (метки, места Toril Explorer, Подземья)
    region    — id региона (вместо или вместе с locations), можно пусто
    source    — откуда карта (обязательно)
    scale     — необязательно: «696 px = 5000 ft» / «80.5 px = 5 miles»

Что делает:
    - картинка → maps/cities/<id>.webp (качество 82); больше --max по стороне — уменьшается;
    - превью maps/previews/<id>.jpg (1400 px, q70), если картинка тяжелее 1 МБ или больше 2500 px;
    - тайлы (tools/maps/tile_map.py), если больше 6000 px по стороне;
    - запись в data/maps.json (существующие id пропускаются, с --replace — заменяются);
    - в конце — сколько файлов уйдёт в выкладку Cloudflare (предел 20 000).
--dry-run только проверяет таблицу и показывает, что будет сделано.
"""
import os, sys, csv, re, argparse, importlib.util
from PIL import Image
import atlas

Image.MAX_IMAGE_PIXELS = None


def parse_scale(s):
    m = re.match(r'\s*([\d.,]+)\s*px\s*=\s*([\d.,]+)\s*(ft|feet|фут\w*|mi|miles?|мил\w*)\s*$', s or '', re.I)
    if not m:
        return None
    px, val, unit = float(m[1].replace(',', '.')), float(m[2].replace(',', '.')), m[3].lower()
    num = lambda v: int(v) if v == int(v) else v
    return {'px': num(px), ('feet' if unit.startswith(('f', 'ф')) else 'miles'): num(val)}


def tile(map_id):
    spec = importlib.util.spec_from_file_location('tile_map', atlas.p('tools', 'maps', 'tile_map.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main(map_id)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--replace', action='store_true')
    ap.add_argument('--max', type=int, default=12000)
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.table, encoding='utf-8-sig')))
    maps = atlas.read_json('data/maps.json')
    have = {m['id']: i for i, m in enumerate(maps)}
    known, regions = atlas.places(), atlas.region_ids()
    errors, plan = [], []
    for n, r in enumerate(rows, 2):
        r = {k: (v or '').strip() for k, v in r.items()}
        mid, locs = r.get('id'), [x for x in re.split(r'[\s;,]+', r.get('locations', '')) if x]
        bad = [x for x in locs if x not in known]
        if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', mid or ''):
            errors.append(f'строка {n}: плохой id «{mid}»')
        elif not os.path.isfile(r.get('file', '')):
            errors.append(f'строка {n} ({mid}): нет файла {r.get("file")}')
        elif bad:
            errors.append(f'строка {n} ({mid}): неизвестные места {bad}')
        elif r.get('region') and r['region'] not in regions:
            errors.append(f'строка {n} ({mid}): неизвестный регион {r["region"]}')
        elif not locs and not r.get('region'):
            errors.append(f'строка {n} ({mid}): нет ни locations, ни region')
        elif not r.get('title_ru') or not r.get('source'):
            errors.append(f'строка {n} ({mid}): пустые title_ru или source')
        elif r.get('scale') and not parse_scale(r['scale']):
            errors.append(f'строка {n} ({mid}): не разобран масштаб «{r["scale"]}»')
        elif mid in have and not a.replace:
            print(f'пропуск {mid}: уже есть в maps.json')
        else:
            plan.append((mid, locs, r))
    if errors:
        print('Ошибки в таблице:\n  ' + '\n  '.join(errors))
        sys.exit(1)

    for mid, locs, r in plan:
        img = Image.open(r['file'])
        w, h = img.size
        k = min(1, a.max / max(w, h))
        W, H = round(w * k), round(h * k)
        tiles = max(W, H) > atlas.TILE_SIDE
        print(f'{mid}: {w}×{h}' + (f' → {W}×{H}' if k < 1 else '') + (' + тайлы' if tiles else ''))
        if a.dry_run:
            continue
        img = img.convert('RGB')
        if k < 1:
            img = img.resize((W, H), Image.LANCZOS)
        rel = f'maps/cities/{mid}.webp'
        img.save(atlas.p(rel), 'WEBP', quality=82, method=6)
        entry = {'id': mid, 'title_ru': r['title_ru'], 'image': rel, 'width': W, 'height': H}
        if locs:
            entry['locations'] = locs
        if r.get('region'):
            entry['region'] = r['region']
        entry['source'] = r['source']
        if r.get('scale'):
            entry['scale'] = parse_scale(r['scale'])
        if os.path.getsize(atlas.p(rel)) > 1e6 or max(W, H) > atlas.PREVIEW_SIDE:
            pv = img.copy()
            pv.thumbnail((1400, 1400), Image.LANCZOS)
            entry['preview'] = f'maps/previews/{mid}.jpg'
            pv.save(atlas.p(entry['preview']), 'JPEG', quality=70, optimize=True)
        print(f'   {os.path.getsize(atlas.p(rel)) / 1e6:.1f} МБ' + (', превью' if 'preview' in entry else ''))
        if mid in have:
            maps[have[mid]] = entry
        else:
            have[mid] = len(maps)
            maps.append(entry)
        atlas.write_lines('data/maps.json', maps)
        if tiles:
            tile(mid)
            maps = atlas.read_json('data/maps.json')

    if not a.dry_run:
        n = atlas.deploy_count()
        print(f'Файлов в выкладке: {n} из {atlas.CF_LIMIT}' + ('  ← ПРЕВЫШЕН ПРЕДЕЛ' if n > atlas.CF_LIMIT else ''))
    print(f'Готово: {len(plan)} карт' + (' (проверка, ничего не записано)' if a.dry_run else ''))


if __name__ == '__main__':
    main()
