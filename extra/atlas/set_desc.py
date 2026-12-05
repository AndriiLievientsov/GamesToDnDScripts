"""Записать описания мест в данные атласа.

    python set_desc.py <описания.json> [--dry-run]

Файл: {"id места": {"desc": "текст по-русски", "source": "откуда (книга, страница)", "wiki_en"?: "...", "wiki_ru"?: "..."}}.
Места ищутся в data/locations.geojson, explorer.geojson, underdark.geojson. desc_ru заменяется;
в source убирается пометка «описание составлено по данным Toril Explorer …» и дописывается
«описание — <source>». Формат файлов сохраняется (одно место в строке).
"""
import sys, json, re, argparse
import atlas

TEMPLATE = re.compile(r';?\s*описание составлено по данным Toril Explorer[^;]*')


def apply(props, d):
    props['desc_ru'] = d['desc'].strip()
    src = TEMPLATE.sub('', props.get('source') or '').strip('; ')
    props['source'] = (src + '; ' if src else '') + 'описание — ' + d['source']
    for k in ('wiki_en', 'wiki_ru'):
        if d.get(k):
            props[k] = d[k]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    todo = json.load(open(a.file, encoding='utf-8'))
    done = set()
    # explorer и underdark: одно место в строке, компактно
    for rel in ('data/explorer.geojson', 'data/underdark.geojson'):
        lines = open(atlas.p(rel), encoding='utf-8').read().split('\n')
        changed = False
        for i, line in enumerate(lines):
            if not line.startswith('{"type":"Feature"'):
                continue
            comma = line.endswith(',')
            f = json.loads(line[:-1] if comma else line)
            pid = f['properties'].get('id')
            if pid in todo:
                apply(f['properties'], todo[pid])
                lines[i] = json.dumps(f, ensure_ascii=False, separators=(',', ':')) + (',' if comma else '')
                done.add(pid); changed = True
        if changed and not a.dry_run:
            open(atlas.p(rel), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    # метки атласа — через scripts/datafile.py
    rest = set(todo) - done
    if rest:
        sys.path.insert(0, atlas.p('scripts'))
        from datafile import load_locations, save_locations
        fc = load_locations(atlas.p('data/locations.geojson'))
        for f in fc['features']:
            pid = f['properties']['id']
            if pid in rest:
                apply(f['properties'], todo[pid]); done.add(pid)
        if not a.dry_run:
            save_locations(fc, atlas.p('data/locations.geojson'))
    missing = set(todo) - done
    print(f'Записано: {len(done)}' + (' (проверка)' if a.dry_run else '') + (f'; не найдены: {sorted(missing)}' if missing else ''))
    if missing:
        sys.exit(1)


if __name__ == '__main__':
    main()
