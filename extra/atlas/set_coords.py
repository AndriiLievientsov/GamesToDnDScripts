"""Записать новые координаты мест (метки атласа, Toril Explorer, Подземье).

    python set_coords.py <координаты.json> [--note "откуда координаты"] [--dry-run]

Файл: {"id места": [lon, lat], ...}. С --note к source дописывается «; <note>» (если такого текста там ещё нет).
coords_source не меняется (approx остаётся approx, пока место не проверено по-настоящему).
Печатает сдвиг каждого места в км. Формат файлов сохраняется.
"""
import sys, json, math, argparse
import atlas


def km(a, b):
    return math.hypot((a[0] - b[0]) * 111 * math.cos(math.radians((a[1] + b[1]) / 2)), (a[1] - b[1]) * 111)


def upd(props, geom, xy, note, log):
    old = geom['coordinates']
    geom['coordinates'] = [round(xy[0], 4), round(xy[1], 4)]
    if note and note not in (props.get('source') or ''):
        props['source'] = ((props.get('source') or '') + '; ' + note).strip('; ')
    log.append((props['id'], round(km(old, xy))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--note')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    todo = json.load(open(a.file, encoding='utf-8'))
    log = []
    for rel in ('data/explorer.geojson', 'data/underdark.geojson'):
        lines = open(atlas.p(rel), encoding='utf-8').read().split('\n')
        changed = False
        for i, line in enumerate(lines):
            if not line.startswith('{"type":"Feature"'):
                continue
            comma = line.endswith(',')
            f = json.loads(line[:-1] if comma else line)
            pid = f['properties'].get('id')
            if pid in todo and f.get('geometry', {}).get('type') == 'Point':
                upd(f['properties'], f['geometry'], todo[pid], a.note, log)
                lines[i] = json.dumps(f, ensure_ascii=False, separators=(',', ':')) + (',' if comma else '')
                changed = True
        if changed and not a.dry_run:
            open(atlas.p(rel), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    sys.path.insert(0, atlas.p('scripts'))
    from datafile import load_locations, save_locations
    fc = load_locations(atlas.p('data/locations.geojson'))
    for f in fc['features']:
        if f['properties']['id'] in todo and f.get('geometry'):
            upd(f['properties'], f['geometry'], todo[f['properties']['id']], a.note, log)
    if not a.dry_run:
        save_locations(fc, atlas.p('data/locations.geojson'))
    for pid, d in sorted(log, key=lambda x: -x[1]):
        print(f'{pid:32} сдвиг {d:5} км')
    missing = set(todo) - {p for p, _ in log}
    print(f'записано: {len(log)}' + (' (проверка)' if a.dry_run else '') + (f'; не найдены: {sorted(missing)}' if missing else ''))


if __name__ == '__main__':
    main()
