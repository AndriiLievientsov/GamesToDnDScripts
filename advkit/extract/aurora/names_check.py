# -*- coding: utf-8 -*-
"""
names_check.py — как имена переданы в русском TLK: варианты, согласованность, сверка с глоссарием.

Запуск:
  python3 names_check.py --en <dialog.tlk EN> --ru <dialog.tlk RU | .txt русификатора> [--ru-patch <csv>]
         --terms <terms.txt> [--glossary <glossary.json|tsv>] --out <names.tsv>

terms.txt — по строке на имя (EN); строки с # — комментарии; можно «EN<TAB>часть/кампания».
Для каждого имени:
  ru_exact  — переводы строк TLK, где весь EN-текст равен имени (подписи существ, мест, предметов), с числом;
  в тексте  — в скольких строках с этим именем в EN русская строка содержит основу главного варианта;
  варианты  — другие русские формы, найденные на месте имени (по выравниванию заглавных слов), с числом;
  глоссарий — принятое имя из глоссария другого проекта (например, Библии Балдура), если EN совпал.
Печатает сводку и только отклонения: несколько вариантов, низкая согласованность, конфликт с глоссарием.
"""
import argparse
import json
import re
import sys
import os
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # для запуска отдельным скриптом
try:  # пакетом: python -m advkit.extract.aurora.names_check
    from .aurora import Tlk, open_tlk
except ImportError:  # отдельным скриптом рядом с aurora.py
    from aurora import Tlk, open_tlk  # noqa

CAPW = re.compile(r"[А-ЯЁ][а-яё'’\-]+")


def derive(idx, Rr, gdf, gN):
    """Русская форма имени по тексту: заглавное слово, которое чаще обычного стоит в строках с именем,
    затем самая частая заглавная фраза с ним (в именительном падеже, если встречается)."""
    df = Counter()
    for i in idx:
        df.update(set(w.lower() for w in CAPW.findall(Rr[i])))
    if not df:
        return ''
    k = len(idx)
    best = max(df, key=lambda w: df[w] / k - gdf.get(w, 0) / gN)
    if df[best] / k < 0.3:
        return ''
    st = best.replace('ё', 'е')[:max(3, len(best) - 2)]
    ph = Counter()
    for i in idx:
        for c in CAP.findall(Rr[i]):
            if st in c.lower().replace('ё', 'е'):
                ph[c] += 1
    return ph.most_common(1)[0][0] if ph else best


CAP = re.compile(r"[А-ЯЁ][а-яё'’\-]+(?:[ \-][А-ЯЁ][а-яё'’\-]+)*")


def stem(s, n=4):
    w = s.split()[0] if s.split() else s
    return w.lower().replace('ё', 'е')[:max(3, min(n, len(w) - 1))]


def load_glossary(path):
    g = {}
    if not path:
        return g
    if path.endswith('.json'):
        rows = json.load(open(path, encoding='utf-8'))
        for r in rows:
            if len(r) < 3 or r[1] == 'Принятое':
                continue
            ru_parts = [p.strip(' «»') for p in re.split(r';', r[1])]
            en_parts = [p.strip() for p in re.split(r';', r[2])]
            if r[1].startswith('Боги:'):
                ru_parts[0] = ru_parts[0].replace('Боги:', '').strip()
            if len(en_parts) != len(ru_parts):
                continue  # строка-перечень, где RU и EN не совпадают по числу — не сопоставлять
            for e, rr in zip(en_parts, ru_parts):
                if e and not e.startswith('—'):
                    g.setdefault(e.lower(), (rr, r[-1] if len(r) > 4 else ''))  # первое (раздел 5.1) главнее
    else:
        for line in open(path, encoding='utf-8'):
            p = line.rstrip('\n').split('\t')
            if len(p) >= 2 and p[0] != 'en':
                g[p[0].lower()] = (p[1], p[2] if len(p) > 2 else '')
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--en', required=True)
    ap.add_argument('--ru', required=True)
    ap.add_argument('--ru-patch')
    ap.add_argument('--terms', required=True)
    ap.add_argument('--glossary')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    en = Tlk(a.en)
    ru = open_tlk(a.ru, a.ru_patch)
    n = min(len(en), len(ru))
    E = [en.get(i) for i in range(n)]
    Rr = [ru.get(i) for i in range(n)]
    gl = load_glossary(a.glossary)
    terms = []
    for line in open(a.terms, encoding='utf-8'):
        line = line.strip()
        if line and not line.startswith('#'):
            p = line.split('\t')
            terms.append((p[0].strip(), p[1].strip() if len(p) > 1 else ''))
    # глобальная частота заглавных слов — чтобы отсеять «Я», «Вы», начала фраз
    gdf = Counter()
    step = max(1, n // 30000)
    sample = range(0, n, step)
    for i in sample:
        gdf.update(set(w.lower() for w in CAPW.findall(Rr[i])))
    gN = len(sample)
    exact_idx = defaultdict(list)
    for i, s in enumerate(E):
        k = s.strip().lower()
        if 0 < len(k) < 60:
            exact_idx[k].append(i)
    out = [['en', 'part', 'ru_game', 'source', 'ru_exact_variants', 'text_hits', 'text_total', 'other_variants', 'glossary', 'flag']]
    flags = 0
    for term, part in terms:
        ex = Counter(Rr[i].strip() for i in exact_idx.get(term.lower(), []) if Rr[i].strip())
        main_ru = ex.most_common(1)[0][0] if ex else ''
        pat = re.compile(r'\b%s\b' % re.escape(term), re.I)
        idx = [i for i in range(n) if pat.search(E[i]) and Rr[i]]
        src = 'подпись'
        if not main_ru and idx:
            main_ru = derive(idx, Rr, gdf, gN)
            src = 'из текста'
        hits = 0
        other = Counter()
        st = stem(main_ru) if main_ru else ''
        for i in idx:
            low = Rr[i].lower().replace('ё', 'е')
            if st and st in low:
                hits += 1
            else:
                caps = [c for c in CAP.findall(Rr[i]) if len(c) > 3]
                for c in caps[:3]:
                    other[c] += 1
        g = gl.get(term.lower())
        flag = []
        if len(ex) > 1:
            flag.append('несколько переводов имени')
        if idx and st and hits / len(idx) < 0.8:
            flag.append('в тексте по-разному (%d%%)' % (100 * hits // len(idx)))
        if g and main_ru and stem(g[0]) != stem(main_ru):
            flag.append('расходится с глоссарием')
        if not main_ru and not idx:
            flag.append('нет в TLK')
        flags += bool(flag)
        out.append([term, part, main_ru, src if main_ru else '', '; '.join('%s×%d' % kv for kv in ex.most_common(5)), str(hits), str(len(idx)),
                    '; '.join('%s×%d' % kv for kv in other.most_common(4)) if flag else '',
                    (g[0] if g else ''), ', '.join(flag)])
        if src == 'из текста' and main_ru and hits < len(idx):
            pass
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        for r in out:
            f.write('\t'.join(x.replace('\t', ' ') for x in r) + '\n')
    print('имён: %d; с отклонениями: %d; файл: %s' % (len(terms), flags, a.out))
    for r in out[1:]:
        if r[-1]:
            print('  %s → %s [%s] %s%s' % (r[0], r[2] or '—', r[-1], ('глоссарий: ' + r[8] + '; ') if r[8] else '',
                                          ('прочее: ' + r[7]) if r[7] else ''))


if __name__ == '__main__':
    main()
