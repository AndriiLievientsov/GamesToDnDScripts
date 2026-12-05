"""Общие функции скриптов для «Атласа Торила»: пути, чтение и запись данных, id мест."""
import os, sys, json, subprocess

ROOT = os.environ.get('TORIL_ATLAS', r'F:\Project\InteractiveDnDWorldMap-master')
BOOKS = r'D:\Claude\Книги'
CF_LIMIT = 20000          # файлов в одной выкладке Cloudflare
TILE_SIDE = 6000          # карты больше этой стороны режем на тайлы
PREVIEW_SIDE = 2500       # больше этой стороны или 1 МБ — нужно превью

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')


def p(*parts):
    return os.path.join(ROOT, *parts)


def read_json(rel):
    return json.load(open(p(rel), encoding='utf-8'))


def write_lines(rel, items):
    """Массив JSON по одному элементу в строке — как в maps.json и adventures.json."""
    open(p(rel), 'w', encoding='utf-8', newline='\n').write(
        '[\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in items) + '\n]\n')


def features(rel):
    return json.load(open(p(rel), encoding='utf-8'))['features']


def places():
    """{id: properties + coords} для меток атласа, мест Toril Explorer и Подземья."""
    out = {}
    for rel in ('data/locations.geojson', 'data/explorer.geojson', 'data/underdark.geojson'):
        for f in features(rel):
            pr = f.get('properties') or {}
            if 'id' in pr and (f.get('geometry') or {}).get('type') in ('Point', None):
                pr = dict(pr, _coords=(f.get('geometry') or {}).get('coordinates'), _file=rel)
                out[pr['id']] = pr
    return out


def region_ids():
    return {f.get('id') or f['properties'].get('id') for f in features('data/regions.geojson')}


def deploy_count():
    """Сколько файлов уйдёт в выкладку: по правилам tools/dev/deploy.py, включая ещё не добавленные в git."""
    sys.path.insert(0, p('tools', 'dev'))
    import deploy
    out = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'],
                         cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout.split('\n')
    keep = [f for f in out if f and not f.startswith(deploy.SKIP_PREFIXES)
            and f not in deploy.SKIP_FILES and not f.endswith('.bat')]
    return len(keep)
