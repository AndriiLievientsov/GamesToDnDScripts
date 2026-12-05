"""Вёрстка одной главы: python3 chapter.py <cfg.json>
cfg: {name, book, chapter, footer?, maps:[[alt,file]] (карта сверху 2-й страницы),
      tops:[{anchor, file, alt, full?}] (картинка сверху/на всю страницу у первого разрыва после anchor),
      fixes:[[a,b]], inline:{ru_page: md}, ending}
"""
import json, sys, re, os, glob
sys.path.insert(0, '/home/claude/s6')
import brewkit
from brewkit import prepare, render as _render, words, CH, OUT, CDN

cfg = json.load(open(sys.argv[1], encoding='utf-8'))
def render(brew, name, shots=False):
    if not cfg.get('even'): return _render(brew, name, shots)
    res = _render('&nbsp;\n\n\\page\n' + brew, name, shots)[1:]
    for r in res: r['id'] = 'p%d' % (int(r['id'][1:]) - 1)
    if shots:
        import glob as _g
        fs = sorted(_g.glob(f'{OUT}/{name}/p_*.png'), key=lambda f: int(f.rsplit('_', 1)[1][:-4]))
        if fs: os.remove(fs[0])
        for f in fs[1:]:
            n = int(f.rsplit('_', 1)[1][:-4]) - 1; os.rename(f, f'{OUT}/{name}/p_{n:02d}.png')
    return res
name = cfg['name']
os.makedirs(f'{OUT}/{name}', exist_ok=True)
# cfg "base": общий шаблон (cfg/shared/*.json) — ключи базы дополняются ключами главы
if cfg.get('base'):
    _b = json.load(open(os.path.join('/home/claude/s6', cfg['base']), encoding='utf-8'))
    for _k, _v in _b.items():
        if _k not in cfg: cfg[_k] = _v
        elif isinstance(_v, list) and _k in ('fixes', 'insert', 'tops', 'move'): cfg[_k] = _v + cfg[_k]
# cfg "append": главы, дописываемые в конец основной (одна непрерывная вёрстка)
SRC = f"{CH}/{cfg['book']}/{cfg['chapter']}"
if cfg.get('append'):
    _txt = open(SRC, encoding='utf-8').read()
    for _f in cfg['append']:
        _txt += '\n\n' + open(f"{CH}/{cfg['book']}/{_f}", encoding='utf-8').read()
    SRC = f"{OUT}/{name}/_src.md"
    open(SRC, 'w', encoding='utf-8').write(_txt)
if cfg.get('keep_headings'): brewkit.fix_headings = lambda t, *a: t
body, imgs, log, applied = prepare(SRC, [tuple(x) for x in cfg.get('fixes', [])])
lines = body.split('\n')
# cfg "insert": [[анкер (подстрока строки), md]] — вставить md перед строкой с анкером
for _a, _md in cfg.get('insert', []):
    _md = _md.replace('@CDN@', CDN)
    _i = next((i for i, l in enumerate(lines) if _a in l), None)
    if _i is None: raise SystemExit('insert anchor not found: ' + _a)
    lines[_i:_i] = _md.split('\n') + ['']
if cfg.get('unwide_max'):   # узкие таблицы (<= N колонок) — из {{wide}} в колонку
    _t = '\n'.join(lines)
    _t = re.sub(r'\{\{wide\n(\|[^\n]*\n(?:\|[^\n]*\n)+)\}\}', lambda m: m.group(1).rstrip('\n') if m.group(1).split('\n')[0].count('|') - 1 <= cfg['unwide_max'] else m.group(0), _t)
    lines = _t.split('\n')
IGN_HEAD = __import__('collections').Counter()
if cfg.get('chunk_tables'):   # длинные таблицы — заранее на куски по N строк с повтором шапки
    _N = cfg['chunk_tables']; _out = []; _i = 0
    while _i < len(lines):
        if lines[_i].startswith('|') and _i + 1 < len(lines) and re.match(r'^\|[:\- |]+\|$', lines[_i + 1]) and (_i == 0 or not lines[_i - 1].startswith('|')):
            _e = _i + 2
            while _e < len(lines) and lines[_e].startswith('|'): _e += 1
            _h = lines[_i:_i + 2]; _rows = lines[_i + 2:_e]
            _wr = _i > 0 and _out and _out[-1].startswith('{{wide')
            _lim = _N * (2.2 if _wr else 1)
            _ch = [[]]; _acc = 0
            for _r in _rows:
                _rl = len(re.sub(r'!\[[^\]]*\]\([^)]*\)(\{[^}]*\})?', '', _r)) + (100 if '![' in _r else 0)
                if _ch[-1] and _acc + _rl > _lim: _ch.append([]); _acc = 0
                _ch[-1].append(_r); _acc += _rl + 60
            for _k, _c in enumerate(_ch):
                if _k:
                    _out += (['}}', '', '{{wide'] if _wr else [''])
                    IGN_HEAD.update(words(_h[0]))
                _out += _h + _c
            _i = _e; continue
        _out.append(lines[_i]); _i += 1
    lines = _out
if cfg.get('unspace_all'):   # статблоки: разделители ':' -> пустая строка (ниже блоки)
    _t = re.sub(r'(\{\{monster.*?\n\}\})', lambda m: m.group(1).replace('\n:\n', '\n\n'), '\n'.join(lines), flags=re.S)
    lines = _t.split('\n')
if cfg.get('prepend'):
    lines[0:0] = cfg['prepend'].split('\n') + ['']
# cfg "tail": md в конец главы как обычный элемент текста (разрывы считаются вместе с ним)
if cfg.get('tail'):
    lines += [''] + cfg['tail'].replace('@CDN@', CDN).split('\n')
for src_a, dst_a in cfg.get('move', []):     # перенос врезки {{...}} ниже по тексту
    i0 = next(i for i, l in enumerate(lines) if src_a in l)
    while not lines[i0].startswith('{{'): i0 -= 1
    i1 = next(q for q in range(i0 + 1, len(lines)) if lines[q].startswith('}}'))
    blk = lines[i0:i1 + 1]; del lines[i0:i1 + 1]
    j = next(i for i, l in enumerate(lines) if dst_a in l)
    lines[j:j] = blk + ['']
footer = cfg.get('footer') or re.search(r'^# (.+)$', body, re.M).group(1)
FOOT = '{{footnote ' + footer.upper() + '}}\n{{pageNumber,auto}}\n'
inline = {f'@@IMG:{k}@@': v for k, v in cfg.get('inline', {}).items()}


def plain(l):
    l = re.sub(r'[“”«»„"\'’‘]', '"', l)
    l = l.replace('—', '-').replace('–', '-')
    return re.sub(r'[*_#>|\\]', '', l).strip()


def find(txt, start=0):
    _raw = txt
    full = next((plain(x).lower() for x in txt.strip().split('\n') if plain(x)), '')
    txt = full[:25]
    if not txt:
        raise SystemExit('cannot locate: <empty>')
    P = [plain(l).lower() for l in lines]
    more = [plain(x).lower()[:20] for x in _raw.split('\n')[1:12] if len(plain(x)) > 3]
    for test in (lambda s: s == full, lambda s: s.startswith(txt), lambda s: txt in s):
        cand = [i for i, s in enumerate(P) if s and test(s)]
        if len(cand) > 1 and more:   # одинаковые начала (шапки таблиц) — уточнить по следующим строкам блока
            sc = [(sum(m in ' '.join(P[i:i + 25]) for m in more), i >= start, -abs(i - start), i) for i in cand]
            cand = [max(sc)[-1]]
        if len(cand) > 1 and start:
            late = [i for i in cand if i >= start]
            if late: cand = late[:1] + [i for i in cand if i not in late[:1]]
        if cand:
            return cand[0]
    raise SystemExit('cannot locate: ' + txt)


def anchor_idx(i):
    j = i
    for q in range(i, -1, -1):          # внутри блока {{ }} — ломаем перед блоком
        if lines[q].startswith('}}') and q != i: break
        if lines[q].startswith('{{'):
            j = q; break
    if lines[j].startswith('{{'):        # вводная фраза «…:» перед блоком — вместе с блоком
        k = j - 1
        while k >= 0 and not lines[k].strip(): k -= 1
        if k >= 0 and lines[k].rstrip().endswith(':') and len(lines[k]) < 400 and not lines[k].startswith(('#', '{{', '}}')):
            j = k
    k = j - 1                            # заголовок перед элементом — тянем с собой
    while k >= 0 and not lines[k].strip(): k -= 1
    while k >= 0 and (lines[k].startswith('#') or re.match(r'^\*[^*].*\*$', lines[k]) or re.match(r'^!\[[^\]]*\]\([^)]*\)\{[^}]*float', lines[k])):
        j = k; k -= 1
        while k >= 0 and not lines[k].strip(): k -= 1
    return j


tops = [dict(t) for t in cfg.get('tops', [])]
for alt, f in reversed(cfg.get('maps', [])):
    tops.insert(0, dict(anchor=None, file=f, alt=f'Карта: {footer}'))
for t in tops:
    t['pos'] = 0 if not t.get('anchor') else find(t['anchor'])


def top_md(t):
    if t.get('full'):
        return '![%s](%s){position:absolute,top:0,left:0,width:100%%,height:100%%,object-fit:contain}\n\n\\page\n\n' % (t['alt'], CDN + t['file'])
    return '{{wide\n![%s](%s){width:100%%}\n}}\n\n' % (t['alt'], CDN + t['file'])


def assemble(breaks):
    ins = {}
    for i, kind, tl in breaks:
        if kind == 'column':
            ins[i] = '\\column\n\n'
        else:
            ins[i] = FOOT + '\n\\page\n\n' + ''.join(top_md(tops[t]) for t in tl)
    out = []
    for i, l in enumerate(lines):
        if i in ins: out.append(ins[i])
        out.append(l)
    b = '\n'.join(out)
    for tok, md in inline.items():
        b = b.replace(tok, md)
    b = re.sub(r'@@IMG:\d+@@\n?', '', b)
    return b.rstrip() + '\n\n' + cfg.get('ending', '') + FOOT



def page_start(pid):
    n = int(str(pid).lstrip('p')); starts = [0]
    for x, k, tl in sorted(breaks):
        if k != 'page': continue
        starts.append(x)
        for t in tl:
            if tops[t].get('full'): starts.append(x)
    return starts[n - 1] if n - 1 < len(starts) else starts[-1]

IGN_HEAD = globals().get('IGN_HEAD') or __import__('collections').Counter()
breaks = []        # (line_idx, kind, [tops])
# cfg "breaks": [[анкер, "page"|"column"]] — принудительные разрывы (сохраняются при пересчёте)
FORCED = cfg.get('breaks', [])
def _force(bs):
    have = {(x, k) for x, k, t in bs}
    for _a, k in FORCED:
        x = anchor_idx(find(_a))
        if (x, k) not in have: bs.append((x, k, []))
    return sorted(bs, key=lambda b: b[0])
breaks = _force(breaks)
floats = {}
splits = []
for it in range(80):
    brew = assemble(breaks)
    open(f'{OUT}/{name}/_last.md','w',encoding='utf-8').write(brew)
    res = render(brew, name)
    prob = None
    for r in res:
        if r['over']:
            prob = ('over', r); break
        ws = []
        for w in r.get('widows', []):
            try: ai = anchor_idx(find(w[0].split(':', 1)[1], page_start(r['id'])))
            except SystemExit: continue
            if not any(x == ai for x, k, t in breaks): ws.append((ai, w[1]))
        if ws:
            prob = ('widow', ws[0]); break
    placed = {t for x, k, tl in breaks for t in tl}
    if not prob:
        pend = [i for i in range(len(tops)) if i not in placed]
        if pend:
            last = max(i for i, l in enumerate(lines) if l.strip()) + 1
            lines.append('')
            breaks.append((last, 'page', pend))
            continue
        break
    if prob[0] == 'over':
        r0 = prob[1]
        if os.environ.get('BG_DEBUG'): print('     DBG', r0['id'], r0['over'][:2], r0.get('frac'), r0.get('ftag'), r0.get('ftop'))
        txt = r0['over'][0].split(':', 1)[1]
        li = find(txt, page_start(r0['id']))
        # врезка {{note}} не помещается и оставляет большую пустоту — опускаем её ниже по тексту
        bs = anchor_idx(li)
        if r0.get('ftag') == 'DIV' and lines[bs].startswith('{{note') and (r0.get('ftop') or 9999) < 850 and floats.get(bs, 0) < 8:
            be = next(q for q in range(bs + 1, len(lines)) if lines[q].startswith('}}'))
            q = be + 1
            while q < len(lines) and not lines[q].strip(): q += 1
            u0 = q
            while q < len(lines) and lines[q].startswith('#'):
                q += 1
                while q < len(lines) and not lines[q].strip(): q += 1
            if q < len(lines) and not lines[q].startswith(('{{', '}}', '|', '@@')):
                ue = q + 1
                block = lines[bs:be + 1]; unit = lines[u0:ue]
                lines[bs:ue] = unit + [''] + block + ['']
                newb = bs + len(unit) + 1
                floats[newb] = floats.pop(bs, 0) + 1
                breaks = _force([b for b in breaks if b[0] < bs])
                print('   float note down past:', unit[0][:50])
                continue
        # таблица не помещается — режем по строкам, шапку повторяем
        _q = li
        if lines[_q].startswith('{{wide'): _q += 1
        if lines[_q].startswith('|') and (r0.get('frac') or 0) > 0.05:
            t0 = _q
            while t0 > 0 and lines[t0 - 1].startswith('|'): t0 -= 1
            t1 = t0
            while t1 < len(lines) and lines[t1].startswith('|'): t1 += 1
            rows = list(range(t0 + 2, t1))
            k = int(len(rows) * r0['frac'] * 0.92)
            _ts = t0 - 1 if t0 > 0 and lines[t0 - 1].startswith('{{wide') else t0
            if k < 1 and not any(x == _ts for x, kk, tt in breaks):
                breaks = [b for b in breaks if b[0] < _ts]; breaks.append((_ts, 'page', [])); breaks = _force(breaks)
                print('   table (bottom) to next page'); continue
            if k > len(rows) - 3 and len(rows) >= 2:
                if not any(x == _ts for x, kk, tt in breaks) and (r0.get('ftop') or 0) > 150:
                    breaks = [b for b in breaks if b[0] < _ts]; breaks.append((_ts, 'page', [])); breaks = _force(breaks)
                    print('   table to next page'); continue
                k = max(1, len(rows) - 3) if len(rows) >= 4 else 1
            if 1 <= k <= len(rows) - 1:
                cut = rows[k]
                wrapped = t0 > 0 and lines[t0 - 1].startswith('{{wide')
                ins = (['}}', '', '{{wide'] if wrapped else ['']) + lines[t0:t0 + 2]
                lines[cut:cut] = ins
                IGN_HEAD.update(words(' '.join(lines[t0:t0 + 1])))
                newstart = cut + (2 if wrapped else 1)
                breaks = [b for b in breaks if b[0] < t0]
                breaks.append((newstart, 'page', [])); breaks = _force(breaks)
                print('   table split at row', k, '/', len(rows))
                continue
        a = anchor_idx(li); kind = 'page'
        L = lines[li]
        # длинный список не помещается — разрываем страницу между пунктами
        if r0.get('ftag') in ('UL', 'OL') and L.lstrip().startswith(('- ', '* ', '1.')) and (r0.get('frac') or 0) > 0.1:
            items, q = [], li
            while q < len(lines) and (lines[q].startswith(('- ', '* ')) or re.match(r'^\d+\. ', lines[q]) or not lines[q].strip()):
                if lines[q].strip(): items.append(q)
                q += 1
            tot = sum(len(lines[i]) for i in items); acc = 0; cut = None
            for i in items:
                if acc / tot > r0['frac'] * 0.95: break
                cut = i if acc else None; acc += len(lines[i])
            if cut and not any(x == cut for x, k, t in breaks):
                a = cut
                print('   list split at', lines[cut][:40])
        if r0.get('ftag') == 'P' and ((r0.get('frac') or 0) > 0.2 and a == li or (r0.get('frac') or 0) > 0.35) and \
                not L.startswith(('#', '{{', '|', '- ', '}}')) and len(L) > 200:
            cut = int(len(L) * r0['frac'] * 0.97)
            lead = re.match(r'\*{2,3}[^*]+\*{2,3}[.:]?', L)
            minpos = lead.end() + 40 if lead else 60
            cands = [m.end() for m in re.finditer(r'[.!?…»"]\s+(?=[А-ЯЁA-Z«"(])', L) if m.end() <= cut
                     and not re.search(r'(?:\bсм|\bгл|\bт|\bр|\bс|\bф)\.\s+$', L[:m.end()])]   # не резать после сокращений «см.», «гл.»
            if cands and cands[-1] > minpos:
                k = cands[-1]
                lines[li:li + 1] = [L[:k].rstrip(), '', L[k:].lstrip()]
                breaks = [(x + 2 if x > li else x, kk, t) for x, kk, t in breaks]
                splits.append(L[:k].rstrip()[-40:] + ' | ' + L[k:].lstrip()[:40])
                a = li + 2
                print('   split', k, '/', len(L))
    else:
        a, col = prob[1]
        kind = 'column' if col == 1 else 'page'
    if prob[0] == 'over' and any(x == a and k == 'page' for x, k, t in breaks):
        # таблица/блок у самого низа: разрыв прямо перед ним, а не перед заголовком
        _t = li
        if lines[_t].startswith('|'):
            while _t > 0 and lines[_t - 1].startswith('|'): _t -= 1
            if _t > 0 and lines[_t - 1].startswith('{{wide'): _t -= 1
        if _t != a and not any(x == _t for x, k, t in breaks):
            a = _t
    if any(x == a and k == 'page' for x, k, t in breaks):
        raise SystemExit('loop at line %d: %s' % (a, lines[a][:60]))
    breaks = [b for b in breaks if b[0] < a]          # ниже — пересчитать
    placed = {t for x, k, tl in breaks for t in tl}
    tl = []
    if kind == 'page':
        tl = [i for i in range(len(tops)) if i not in placed and tops[i]['pos'] < a]
    breaks.append((a, kind, tl))
    breaks = _force(breaks)
    print('  ', prob[0], kind, tl or '', '←', lines[a][:60])

for f in glob.glob(f'{OUT}/{name}/p_*.png'): os.remove(f)
res = render(brew, name, shots=True)
open(f'{OUT}/{name}/{name}.md', 'w', encoding='utf-8').write(brew)

src = open(SRC, encoding='utf-8').read()
src = re.sub(r'<!--.*?-->', '', src)
wa, wb = words(src), words(brew)
IGN = set(words(' '.join(cfg.get('ignore_added', []) + [m for _a, m in cfg.get('insert', [])] + [t.get('alt', '') for t in tops] + [cfg.get('prepend', ''), cfg.get('ending', ''), cfg.get('tail', '')])))
lost, added = wa - wb, wb - wa
for w in list(added):
    if w in IGN_HEAD: del added[w]; continue
    if w in footer.lower().split() or w in ('auto', 'page', 'wide', 'width', 'column', 'карта') or w in IGN: del added[w]
stats = dict(pages=len(res), lost=dict(lost), added=dict(added), splits=splits, log=log, fixes=len(applied),
             read=(src.count('{{descriptive'), brew.count('{{descriptive')),
             notes=(src.count('{{note'), brew.count('{{note')),
             monsters=(src.count('{{monster'), brew.count('{{monster')),
             tables=(len(re.findall(r'^\|:', src, re.M)), len(re.findall(r'^\|:', brew, re.M))),
             imgs=len(re.findall(r'!\[', brew)), overflow=[r['id'] for r in res if r['over']])
json.dump(stats, open(f'{OUT}/{name}/stats.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(stats, ensure_ascii=False))
