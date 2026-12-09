"""Настройки advkit/llm: advkit.toml (раздел [llm]) + значения по умолчанию.

Порядок поиска файла: --config, затем advkit.toml в текущей папке, затем рядом с корнем репозитория.
Ключ OpenRouter — только из переменной среды OPENROUTER_API_KEY или из файла key_file (вне репозитория).
"""
import os, copy
from pathlib import Path
try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

DEFAULTS = {
    'backend': 'ollama',
    'cache_dir': '',            # пусто → <out>/_llm_cache
    'temperature': 0.2,
    'ollama': {
        'host': 'http://localhost:11434',
        'model': 'qwen3:14b',
        'num_ctx': 16384,       # контекст модели (16 ГБ видеопамяти: 14b + 16k помещаются)
        'chunk_tokens': 9000,   # сколько входного текста класть в один запрос
        'think': False,         # у qwen3 выключить «размышления» — быстрее
        'keep_alive': '2m',
        'timeout': 600,
    },
    'openrouter': {
        'base': 'https://openrouter.ai/api/v1',
        'models': [],           # пусто → выбрать бесплатные автоматически (см. llm-models)
        'prefer': ['nemotron', 'muse', 'qwen', 'deepseek', 'llama', 'gemma', 'glm', 'kimi', 'mistral'],
        'exclude': ['toolcall', 'decider', 'embed', 'rerank', 'guard', 'vl', '1.7b', '3b'],
        'chunk_tokens': 100000,
        'daily_limit': 50,      # 1000 после разовой покупки кредитов на $10
        'key_file': '',
        'timeout': 600,
        'referer': 'https://github.com/AndriiLievientsov/GamesToDnDScripts',
        'title': 'advkit',
    },
}


def _merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            _merge(a[k], v)
        else:
            a[k] = v
    return a


def find_config(path=None):
    if path:
        return Path(path)
    for p in (Path.cwd() / 'advkit.toml', Path(__file__).resolve().parents[2] / 'advkit.toml'):
        if p.exists():
            return p
    return None


def load(path=None):
    cfg = copy.deepcopy(DEFAULTS)
    p = find_config(path)
    if p and p.exists():
        if tomllib is None:
            raise SystemExit('Нужен Python 3.11+ для чтения advkit.toml')
        data = tomllib.loads(p.read_text(encoding='utf-8'))
        _merge(cfg, data.get('llm', {}))
        cfg['_file'] = str(p)
    return cfg


def openrouter_key(cfg):
    k = os.environ.get('OPENROUTER_API_KEY', '').strip()
    if k:
        return k
    kf = cfg['openrouter'].get('key_file')
    if kf and Path(kf).exists():
        return Path(kf).read_text(encoding='utf-8').strip()
    return ''
