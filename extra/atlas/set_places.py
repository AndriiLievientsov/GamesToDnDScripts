"""Нанести места атласа на локальные карты: записать places в data/maps.json.

    python set_places.py <точки.json> [--dry-run]

Файл: {"id карты": {"id места": [x, y], ...}} — пиксели от левого верхнего угла картинки
(снимаются по сетке из grid_view.py). Точки добавляются к уже размеченным (повторный id — заменяется).
Если у карты нет region, id мест дописываются и в её locations — тогда в карточке места появится
кнопка этой карты. Проверяется, что место существует и точка лежит в пределах картинки.
"""
import sys, json, argparse
import atlas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    todo = json.load(open(a.file, encoding='utf-8'))
    known = atlas.places()
    maps = atlas.read_json('data/maps.json')
    by = {m['id']: m for m in maps}
    errors = []
    for mid, pts in todo.items():
        m = by.get(mid)
        if not m:
            errors.append(f'нет карты {mid}'); continue
        for pid, (x, y) in pts.items():
            if pid not in known:
                errors.append(f'{mid}: нет места {pid}')
            elif not (0 <= x <= m['width'] and 0 <= y <= m['height']):
                errors.append(f'{mid}: {pid} [{x}, {y}] вне картинки {m["width"]}×{m["height"]}')
    if errors:
        sys.exit('Ошибки:\n  ' + '\n  '.join(errors))
    for mid, pts in todo.items():
        m = by[mid]
        m['places'] = {**m.get('places', {}), **{k: [round(v[0]), round(v[1])] for k, v in pts.items()}}
        added = []
        if not m.get('region'):
            locs = m.setdefault('locations', [])
            added = [p for p in pts if p not in locs]
            locs.extend(added)
        print(f'{mid}: точек {len(m["places"])}' + (f', в locations +{len(added)}' if added else ''))
    if not a.dry_run:
        atlas.write_lines('data/maps.json', maps)


if __name__ == '__main__':
    main()
