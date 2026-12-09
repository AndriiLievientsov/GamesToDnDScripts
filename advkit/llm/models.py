"""Что доступно: модели Ollama на ПК и бесплатные модели OpenRouter; пробный запрос.

  python -m advkit llm-models [--config advkit.toml] [--ping ollama|openrouter] [--model ИМЯ]
"""
import argparse, json
from . import config as C
from .client import _get, openrouter_free, pick_models, Client


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config'); ap.add_argument('--ping', choices=['ollama', 'openrouter'])
    ap.add_argument('--model')
    a = ap.parse_args(argv)
    cfg = C.load(a.config)
    print(f"Настройки: {cfg.get('_file', 'по умолчанию')}")
    try:
        tags = _get(cfg['ollama']['host'].rstrip('/') + '/api/tags', timeout=10).get('models', [])
        print('Ollama:', ', '.join(f"{m['name']} ({m.get('size', 0)/1e9:.1f} ГБ)" for m in tags) or 'нет моделей')
    except Exception as e:
        print(f'Ollama: недоступна ({e})')
    try:
        free = openrouter_free(cfg)
        print(f'OpenRouter, бесплатных текстовых моделей: {len(free)}')
        for m in sorted(free, key=lambda m: -m['ctx'])[:25]:
            print(f"  {m['id']:55s} контекст {m['ctx']:>8}")
        need = int(cfg['openrouter']['chunk_tokens']) + 8000
        print('Выбор по умолчанию (запасные по порядку):', ', '.join(pick_models(cfg, need)) or '—')
    except Exception as e:
        print(f'OpenRouter: список не получен ({e})')
    if a.ping:
        cl = Client(cfg, a.ping, a.model, None)
        print(f'Пробный запрос → {cl.label}')
        print('Ответ:', cl.chat('Отвечай одним словом.', 'Столица Франции?', max_tokens=300))


if __name__ == '__main__':
    main()
