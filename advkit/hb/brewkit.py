"""Этап 6: конвейер вёрстки главы в брю Homebrewery V3.
python3 brewkit.py <book> <chapter.md> [--fixes fixes.json]
"""
import re, json, os, sys, subprocess, ast, collections

SCR = '/home/claude/s6/data'
CH = SCR + '/text/chapters'
CDN = 'https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/'
LOCAL = 'http://localhost:8765/art/'
HB = '/home/claude/hbr'
OUT = '/home/claude/s6/out'
CAT = json.load(open(SCR + '/02_catalog.json'))

W = re.compile(r'[А-Яа-яЁёA-Za-z0-9]+')


# ---------------- каталог: картинки по странице RU ----------------
def imgs_for_page(p):
    res = []
    for x in CAT:
        if any(a == f'RU стр.{p}' for a in x['anchors']):
            res.append(x)
    return res


def img_file(x):
    return x.get('file_ru') or x['file']


# ---------------- заголовки ----------------
def proper_nouns(text):
    """слова, которые в тексте пишутся с заглавной не в начале предложения"""
    cap, low = collections.Counter(), collections.Counter()
    body = '\n'.join(l for l in text.split('\n') if not l.startswith('#'))
    for m in re.finditer(r'(?<=[a-zа-яё,;:)»"] )([А-ЯЁ][а-яё\-]+)', body):
        cap[m.group(1).lower()] += 1
    for m in re.finditer(r'\b([а-яё][а-яё\-]+)', body):
        low[m.group(1)] += 1
    return {w for w, c in cap.items() if c > low.get(w, 0)}


def sentence_case(t, pn):
    words = t.split(' ')
    out = []
    for i, w in enumerate(words):
        lw = w.lower()
        core = re.sub(r'[^а-яёa-z\-]', '', lw)
        if i == 0 or core in pn:
            out.append(lw[:1].upper() + lw[1:] if lw else lw)
            if i and core in pn:
                k = lw.find(core[:1]); out[-1] = lw[:k] + lw[k:k + 1].upper() + lw[k + 1:]
        else:
            out.append(lw)
    return ' '.join(out)


LOC = re.compile(r'^([A-ZА-ЯЁ]{1,2}\d+[a-zа-я]?(?:\s*[-–]\s*[A-ZА-ЯЁ]{0,2}\d+)?)\.\s*(.*)$')


def fix_headings(t, extra_pn=()):
    pn = proper_nouns(t) | set(extra_pn)

    def head(m):
        lv, x = m.group(1), m.group(2).strip()
        if x.upper() == x and re.search('[А-ЯЁ]{3}', x):
            x = sentence_case(x, pn)
        if lv == '#####':
            return f'##### {x}'
        if lv == '#':
            return f'# {x}'
        if lv == '##':
            return f'## {x}'
        if lv == '###':
            if x.lower().startswith('локации'):
                return f'## {x}'
            return f'### {x}'
        if lv == '####':
            if LOC.match(x):
                return f'### {x}'
            return f'#### {x}'
        return m.group(0)
    t = re.sub(r'^(#{1,5}) (.+)$', head, t, flags=re.M)
    for a, b in HEAD_OVR.items():
        t = re.sub(r'^(#{1,5}) ' + re.escape(a) + r'[ \t]*$', lambda m: m.group(1) + ' ' + b, t, flags=re.M)
    return t


HEAD_OVR = {'Особенности Хижины': 'Особенности хижины', 'Локации Хижины': 'Локации хижины', 'Перечень Врагов': 'Перечень врагов',
            'Обломки Судов': 'Обломки судов', 'Путешествие к Кругу': 'Путешествие к кругу', 'Покидая Обитель': 'Покидая обитель',
            'Первые Задания': 'Первые задания', 'Следующие Задания': 'Следующие задания', 'Харбин Вестер, Староста': 'Харбин Вестер, староста',
            'Приложение А: СОРАТНИКИ': 'Приложение А: Соратники', 'Приложение В: СУЩЕСТВА': 'Приложение В: Существа', 'Дон-джон Раскин': 'Дон-Джон Раскин'}


# ---------------- типовые артефакты ----------------
def generic_fixes(t):
    log = []
    # *a* *b* -> *a b* (курсив, разбитый на куски)
    n = 0
    def mi(m):
        nonlocal n; n += 1; return f'*{m.group(1)} {m.group(2)}*'
    for _ in range(3):
        t = re.sub(r'(?<![*\w])\*([^*\s][^*\n]*?[^*\s]|[^*\s])\* \*([^*\s][^*\n]*?[^*\s]|[^*\s])\*(?![*\w])', mi, t)
    if n: log.append(f'склеен разбитый курсив: {n}')
    # отсутствующий пробел после курсива/жирного перед буквой: *(knock)*или
    k = len(re.findall(r'(?<=\*)(?=[А-Яа-яЁё])', t))
    t2 = re.sub(r'((?<![*\w])\*[^*\s][^*\n]*?[^*\s]\*)(?=[А-Яа-яЁё])', r'\1 ', t)
    if t2 != t: log.append('пробел после курсива')
    t = t2
    # оторванное «Попадание:» внутри врезки/текста
    t2 = re.sub(r'(\*[^*\n]*атака[^*\n]*\*:?[^\n]*?)\n\n\*\*\*Попадание:\*\*\*', r'\1 *Попадание:*', t)
    if t2 != t: log.append('«Попадание» присоединено к атаке')
    t = t2
    # двойные пробелы
    t = re.sub(r'(?<=\S)  +(?=\S)', ' ', t)
    return t, log


# ---------------- подготовка тела главы ----------------
def prepare(path, fixes=()):
    t = open(path, encoding='utf-8').read()
    imgs = []
    def im(m):
        p = int(m.group(1))
        imgs.append(p)
        return f'@@IMG:{p}@@'
    t = re.sub(r'<!-- IMG #\d+ \S+ \(RU p\.(\d+)\) -->', im, t)
    t = re.sub(r'<!-- IMG RU p\.(\d+) \S+ -->', im, t)
    t = re.sub(r'<!--.*?-->\n?', '', t)
    t, log = generic_fixes(t)
    applied = []
    for a, b in fixes:
        if a not in t:
            raise SystemExit(f'fix not found: {a[:60]}')
        t = t.replace(a, b); applied.append((a, b))
    t = fix_headings(t)
    t = re.sub(r'\n{3,}', '\n\n', t)
    t = re.sub(r'^(# .+)\n\n', r'\1\n:\n', t, count=1, flags=re.M)  # без буквицы, как в EN
    return t, imgs, log, applied


# ---------------- сборка брю ----------------
TOPS = []


def assemble(body, breaks, footer, maps, inline_imgs, ending=''):
    """breaks: list of (anchor, kind); kind: page|column|page+map"""
    FOOT = '{{footnote ' + footer.upper() + '}}\n{{pageNumber,auto}}\n'
    b = body
    for anchor, kind in breaks:
        if b.count(anchor) < 1:
            raise SystemExit('anchor not found: ' + anchor)
        i = b.index(anchor)
        # anchor должна начинаться с начала строки
        if kind == 'page':
            rep = FOOT + '\n\\page\n\n'
        elif kind == 'column':
            rep = '\\column\n\n'
        elif kind == 'page+map':
            rep = FOOT + '\n\\page\n\n' + ''.join('{{wide\n![%s](%s){width:100%%}\n}}\n\n' % (alt, CDN + f) for alt, f in maps)
        elif kind.startswith('page+top:'):
            rep = FOOT + '\n\\page\n\n'
            for i in kind.split(':', 1)[1].split(','):
                t = TOPS[int(i)]
                if t.get('full'):
                    rep += '![%s](%s){position:absolute,top:0,left:0,width:100%%,height:100%%,object-fit:contain}\n\n\\page\n\n' % (t['alt'], CDN + t['file'])
                else:
                    rep += '{{wide\n![%s](%s){width:100%%}\n}}\n\n' % (t['alt'], CDN + t['file'])
        elif kind == 'map':
            rep = ''.join('{{wide\n![%s](%s){width:100%%}\n}}\n\n' % (alt, CDN + f) for alt, f in maps)
        b = b[:i] + rep + b[i:]
    for tok, md in inline_imgs.items():
        b = b.replace(tok, md)
    b = re.sub(r'@@IMG:\d+@@\n?', '', b)
    return b.rstrip() + '\n\n' + ending + FOOT


CHECK = '/home/claude/pilot/check.py'


def render(brew, name, shots=False):
    open(f'{HB}/build/{name}.md', 'w', encoding='utf-8').write(brew.replace(CDN, LOCAL))
    subprocess.run(['node', 'render.mjs', f'build/{name}.md', os.environ.get('HB_CSS','/home/claude/pilot/sim.css'), f'build/{name}.html'], cwd=HB, capture_output=True)
    args = ['python3', CHECK, f'http://localhost:8765/{name}.html'] + ([f'{OUT}/{name}/p'] if shots else [])
    out = subprocess.run(args, capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(out.stderr[-2000:])
    return [ast.literal_eval(l) for l in out.stdout.strip().split('\n') if l.startswith('{')]


def words(s):
    s = re.sub(r'!\[[^\]]*\]\([^)]*\)\{[^}]*\}', '', s)
    s = re.sub(r'\{\{(footnote|pageNumber)[^}]*\}\}', '', s)
    s = re.sub(r'\{\{(wide|note|descriptive|monster,frame|classTable,frame)', '', s)
    return collections.Counter(w.lower() for w in W.findall(s))


def pre_fix_text(path):
    """текст главы в том виде, к которому применяются cfg-fixes"""
    t = open(path, encoding='utf-8').read()
    t = re.sub(r'<!-- IMG #\d+ \S+ \(RU p\.(\d+)\) -->', lambda m: f'@@IMG:{m.group(1)}@@', t)
    t = re.sub(r'<!-- IMG RU p\.(\d+) \S+ -->', lambda m: f'@@IMG:{m.group(1)}@@', t)
    t = re.sub(r'<!--.*?-->\n?', '', t)
    return generic_fixes(t)[0]
