"""Клиент к двум исполнителям: Ollama (локально) и OpenRouter (бесплатные модели).

Только стандартная библиотека. Кэш по хэшу запроса: повторный запуск не тратит запросы.
"""
import json, time, hashlib, re, urllib.request, urllib.error
from datetime import datetime, timezone
from pathlib import Path
from . import config as C


class DailyLimit(Exception):
    """Дневной лимит бесплатных запросов OpenRouter исчерпан — продолжить завтра тем же запуском."""


class LLMError(Exception):
    pass


def _post(url, body, headers, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'),
                                 headers={'Content-Type': 'application/json', **headers}, method='POST')
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def _get(url, headers=None, timeout=60):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


_THINK = re.compile(r'<think>.*?</think>\s*', re.S)


def _clean(text):
    return _THINK.sub('', text or '').strip()


# ---------- выбор бесплатных моделей OpenRouter ----------

def openrouter_free(cfg):
    o = cfg['openrouter']
    data = _get(o['base'] + '/models', timeout=60).get('data', [])
    out = []
    for m in data:
        mid = m.get('id', '')
        p = m.get('pricing', {}) or {}
        free = mid.endswith(':free') or (str(p.get('prompt')) in ('0', '0.0') and str(p.get('completion')) in ('0', '0.0'))
        arch = m.get('architecture', {}) or {}
        outs = arch.get('output_modalities') or ['text']
        ins = arch.get('input_modalities') or ['text']
        if not free or 'text' not in outs or 'text' not in ins:
            continue
        out.append({'id': mid, 'ctx': int(m.get('context_length') or 0), 'name': m.get('name', '')})
    return out


def pick_models(cfg, need_ctx):
    o = cfg['openrouter']
    if o['models']:
        return list(o['models'])
    cands = [m for m in openrouter_free(cfg)
             if m['ctx'] >= need_ctx and not any(x in m['id'].lower() for x in o['exclude'])]

    def rank(m):
        mid = m['id'].lower()
        pref = next((i for i, p in enumerate(o['prefer']) if p in mid), len(o['prefer']))
        return (pref, -m['ctx'])
    cands.sort(key=rank)
    return [m['id'] for m in cands[:4]]


# ---------- клиент ----------

class Client:
    def __init__(self, cfg, backend=None, model=None, cache_dir=None, log=print):
        self.cfg = cfg
        self.backend = backend or cfg['backend']
        self.log = log
        self.cache = Path(cache_dir) if cache_dir else None
        if self.cache:
            self.cache.mkdir(parents=True, exist_ok=True)
        self.stats = {'requests': 0, 'cached': 0, 'errors': 0, 'in_tokens': 0, 'out_tokens': 0, 'seconds': 0.0}
        if self.backend == 'ollama':
            self.models = [model or cfg['ollama']['model']]
        elif self.backend == 'openrouter':
            self.key = C.openrouter_key(cfg)
            if not self.key:
                raise SystemExit('Нет ключа OpenRouter: задайте переменную среды OPENROUTER_API_KEY '
                                 'или key_file в [llm.openrouter] файла advkit.toml')
            self.models = [model] if model else pick_models(cfg, need_ctx=self.chunk_tokens + 8000)
            if not self.models:
                raise SystemExit('Не нашлось бесплатных моделей OpenRouter с нужным контекстом: '
                                 'запустите llm-models и впишите models в advkit.toml')
            self._day_file = (self.cache or Path('.')) / 'openrouter_day.json'
        else:
            raise SystemExit(f'Неизвестный исполнитель: {self.backend} (ollama | openrouter)')

    @property
    def chunk_tokens(self):
        return int(self.cfg[self.backend]['chunk_tokens'])

    @property
    def label(self):
        return f'{self.backend}:{self.models[0]}'

    # --- дневной счётчик OpenRouter (UTC) ---
    def _day(self):
        today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        d = {}
        if self._day_file.exists():
            d = json.loads(self._day_file.read_text(encoding='utf-8'))
        if d.get('date') != today:
            d = {'date': today, 'used': 0}
        return d

    def _count(self):
        d = self._day(); d['used'] += 1
        self._day_file.write_text(json.dumps(d), encoding='utf-8')

    # --- кэш ---
    def _key(self, system, user, extra):
        h = hashlib.sha256(json.dumps([self.backend, self.models[0], system, user, extra],
                                      ensure_ascii=False).encode('utf-8')).hexdigest()
        return h

    def chat(self, system, user, max_tokens=2000):
        extra = {'t': self.cfg['temperature'], 'mt': max_tokens}
        key = self._key(system, user, extra)
        cf = self.cache / f'{key}.json' if self.cache else None
        if cf and cf.exists():
            self.stats['cached'] += 1
            return json.loads(cf.read_text(encoding='utf-8'))['text']
        t0 = time.time()
        text, model, tin, tout = (self._ollama if self.backend == 'ollama' else self._openrouter)(system, user, max_tokens)
        dt = time.time() - t0
        self.stats['requests'] += 1; self.stats['seconds'] += dt
        self.stats['in_tokens'] += tin; self.stats['out_tokens'] += tout
        if cf:
            cf.write_text(json.dumps({'model': model, 'text': text, 'in': tin, 'out': tout,
                                      'sec': round(dt, 1)}, ensure_ascii=False), encoding='utf-8')
        return text

    def _ollama(self, system, user, max_tokens):
        o = self.cfg['ollama']
        body = {'model': self.models[0], 'stream': False, 'keep_alive': o['keep_alive'],
                'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}],
                'options': {'num_ctx': int(o['num_ctx']), 'temperature': self.cfg['temperature'],
                            'num_predict': max_tokens}}
        if o.get('think') is False:
            body['think'] = False
        for attempt in range(3):
            try:
                r = _post(o['host'].rstrip('/') + '/api/chat', body, {}, o['timeout'])
                return (_clean(r.get('message', {}).get('content')), self.models[0],
                        r.get('prompt_eval_count', 0), r.get('eval_count', 0))
            except urllib.error.HTTPError as e:
                msg = e.read().decode('utf-8', 'replace')
                if 'think' in body and 'think' in msg.lower():
                    body.pop('think'); continue           # старая Ollama или модель без «размышлений»
                self.stats['errors'] += 1
                raise LLMError(f'Ollama {e.code}: {msg[:300]}')
            except urllib.error.URLError as e:
                self.stats['errors'] += 1
                if attempt == 2:
                    raise LLMError(f'Ollama недоступна ({o["host"]}): {e.reason}. Запущена ли Ollama?')
                time.sleep(5)

    def _openrouter(self, system, user, max_tokens):
        o = self.cfg['openrouter']
        if self._day()['used'] >= int(o['daily_limit']):
            raise DailyLimit(f'дневной лимит {o["daily_limit"]} запросов (UTC) исчерпан')
        hdr = {'Authorization': f'Bearer {self.key}', 'HTTP-Referer': o['referer'], 'X-Title': o['title']}
        msgs = [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]
        last = ''
        for model in list(self.models):
            for attempt in range(4):
                body = {'model': model, 'messages': msgs, 'temperature': self.cfg['temperature'],
                        'max_tokens': max_tokens}
                try:
                    self._count()
                    r = _post(o['base'] + '/chat/completions', body, hdr, o['timeout'])
                    if 'error' in r:
                        raise LLMError(json.dumps(r['error'], ensure_ascii=False)[:300])
                    ch = (r.get('choices') or [{}])[0]
                    text = _clean((ch.get('message') or {}).get('content'))
                    if not text:
                        raise LLMError('пустой ответ')
                    u = r.get('usage', {}) or {}
                    if model != self.models[0]:      # дальше работать на той, что ответила
                        self.models.remove(model); self.models.insert(0, model)
                    return text, r.get('model', model), u.get('prompt_tokens', 0), u.get('completion_tokens', 0)
                except urllib.error.HTTPError as e:
                    msg = e.read().decode('utf-8', 'replace'); last = f'{model} {e.code}: {msg[:200]}'
                    self.stats['errors'] += 1
                    if e.code == 429 and ('per-day' in msg or 'per day' in msg or 'free-models-per-day' in msg):
                        raise DailyLimit('OpenRouter: дневной лимит бесплатных запросов')
                    if e.code == 429 or e.code >= 500:
                        wait = int(e.headers.get('Retry-After') or 0) or (10 * (attempt + 1))
                        self.log(f'  ! {model}: {e.code}, жду {wait} с'); time.sleep(min(wait, 90)); continue
                    break                                  # 400/404 — модель не подходит, следующая
                except (urllib.error.URLError, TimeoutError, LLMError) as e:
                    last = f'{model}: {e}'; self.stats['errors'] += 1; time.sleep(5)
            self.log(f'  ! модель {model} не ответила, пробую следующую')
        raise LLMError(f'OpenRouter: ни одна модель не ответила; последняя ошибка — {last}')
