"""Линтер текста книги: то, что Библия запрещает, но легко пропустить глазами.

    python -m advkit.check.lint_book книга.(txt|md) [--glossary глоссарий.tsv] [--rules правила.txt]

Ищет: пометки ✔ ⚠ ✎ ✗ [V] [!] [A]; отсылки к игре («в игре», «по игре», «из игры», «в оригинале»,
«по прохождению», «в источниках», названия изданий из --rules); написания из колонки «не писать»
глоссария (TSV: принятое<TAB>не писать через «;»); «е» вместо «ё» в словах из глоссария; флаги [Ф: …]
(список с числом употреблений — сверить с реестром И.1). Печатает место (номер строки) и 60 символов
контекста. Строки, где запрет законен (титул, титры), исключаются через --skip «подстрока».
"""
import re, sys, collections

MARKS = ['✔', '⚠', '✎', '✗', '[V]', '[!]', '[A]']
REFS = ['в игре', 'по игре', 'из игры', 'как в игре', 'в оригинале', 'в первоисточнике', 'по прохождению',
        'в источниках', 'это моё решение', 'авторская надстройка']

def load_gloss(p):
    bad = {}
    for l in open(p, encoding='utf-8'):
        if '\t' not in l or l.startswith('#'): continue
        ok, nots = l.rstrip('\n').split('\t')[:2]
        for w in nots.split(';'):
            w = w.strip()
            if w: bad[w] = ok
    return bad

def main(argv):
    path = argv[0]; get = lambda k: argv[argv.index(k) + 1] if k in argv else None
    lines = open(path, encoding='utf-8').read().split('\n')
    extra = [x.strip() for x in open(get('--rules'), encoding='utf-8')] if get('--rules') else []
    gloss = load_gloss(get('--glossary')) if get('--glossary') else {}
    skip = [argv[i + 1] for i, v in enumerate(argv) if v == '--skip']
    found = collections.defaultdict(list)
    for n, l in enumerate(lines, 1):
        if any(s in l for s in skip): continue
        low = l.lower()
        for m in MARKS:
            if m in l: found['пометка ' + m].append(n)
        for r in REFS + [e for e in extra if e]:
            for mm in re.finditer(r'(?<![А-Яа-яЁё])' + re.escape(r.lower()) + r'(?![а-яё])', low):
                found['отсылка «' + r + '»'].append(n)
        for w, ok in gloss.items():
            if re.search(r'(?<![А-Яа-яЁё])' + re.escape(w) + r'(?![а-яё])', l):
                found[f'не писать «{w}» → «{ok}»'].append(n)
    flags = collections.Counter(re.findall(r'\[Ф:\s*([^\]]+?)\]', '\n'.join(lines)))
    for k, v in sorted(found.items()):
        print(f'{k}: {len(v)} — строки {v[:12]}' + (' …' if len(v) > 12 else ''))
        for n in v[:3]: print('      ', lines[n - 1].strip()[:110])
    print(f'флагов разных: {len(flags)}; всего: {sum(flags.values())}')
    if '--flags' in argv:
        for f, c in flags.most_common(): print(f'   {c:4d}  {f}')
    sys.exit(1 if found else 0)

if __name__ == '__main__':
    main(sys.argv[1:])
