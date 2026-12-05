"""Выписки из книг владельца о местах атласа — чтобы писать описания и заметки, не читая книги целиком.

    python book_snippets.py <файл.md> [id или название ...] [--book часть названия книги]
                            [--ctx 2] [--max 6] [--all-desc template]

Места задаются id (метки, Toril Explorer, Подземье) или прямо названием. Ищутся английское и
русское названия и варианты из словаря (data/glossary.csv, variants_seen); у русских слов длиннее
5 букв отбрасывается окончание, чтобы ловить падежи («Невервинтер» → «Невервинте…»).
--all-desc template — взять все места Toril Explorer с составленным описанием
(«описание составлено по данным Toril Explorer» в source): их стоит заменить настоящими.

Результат — Markdown: место → книга → страница (по маркерам «## Стр. N») и абзац вокруг
совпадения (±--ctx строк), не больше --max выписок на книгу.
"""
import os, re, csv, bisect, argparse
import atlas

MD = os.path.join(atlas.BOOKS, 'md')


def stem(w):
    return w[:-2] if len(w) > 6 else w[:-1] if len(w) > 5 else w


def patterns(names):
    """Регулярное выражение и подстроки для быстрой предпроверки (первое слово каждого названия)."""
    out, keys = set(), set()
    for n in names:
        n = n.strip()
        if len(n) < 4:
            continue
        parts = n.split()
        if re.search('[а-яё]', n, re.I):
            parts[-1] = stem(parts[-1])
            out.add(r'(?<![а-яё])' + r'\s+'.join(map(re.escape, parts)) + r'[а-яё]{0,3}(?![а-яё])')
        else:
            out.add(r'\b' + r'\s+'.join(map(re.escape, parts)) + r'\b')
        keys.add(parts[0].lower())
    return (re.compile('|'.join(sorted(out, key=len, reverse=True)), re.I), keys) if out else (None, keys)


def load_books(only):
    """{книга: (строки, весь текст, начало каждой строки, страница каждой строки)}."""
    books = {}
    for f in sorted(os.listdir(MD)):
        if f.endswith('.md') and not f.startswith('_') and (not only or only.lower() in f.lower()):
            text = open(os.path.join(MD, f), encoding='utf-8', errors='replace').read()
            lines = text.split('\n')
            starts, pages, pos, page = [], [], 0, '?'
            for line in lines:
                m = re.match(r'##\s*Стр\.\s*(\d+)', line)
                if m:
                    page = m[1]
                starts.append(pos); pages.append(page)
                pos += len(line) + 1
            books[f[:-3]] = (lines, text, starts, pages, text.lower())
    return books


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('what', nargs='*')
    ap.add_argument('--book')
    ap.add_argument('--ctx', type=int, default=2)
    ap.add_argument('--max', type=int, default=6)
    ap.add_argument('--all-desc', choices=['template'])
    a = ap.parse_args()

    known = atlas.places()
    gl = {r['name_en']: r for r in csv.DictReader(open(atlas.p('data/glossary.csv'), encoding='utf-8'))}
    targets = list(a.what)
    if a.all_desc:
        targets += [i for i, pr in known.items() if 'составлено по данным Toril Explorer' in (pr.get('source') or '')]
    books = load_books(a.book)
    res, found = [], 0
    for t in targets:
        pr = known.get(t)
        names = [t] if not pr else [pr.get('name_en') or '', pr.get('name_ru') or '']
        if pr and pr.get('name_en') in gl:
            names += [v for v in re.split(r'[;|/]', gl[pr['name_en']].get('variants_seen') or '') if v.strip()]
        rx, keys = patterns(names)
        title = f'## {pr["name_ru"]} ({pr["name_en"]}, `{t}`)' if pr else f'## {t}'
        block = []
        for book, (lines, text, starts, pages, low) in books.items() if rx else []:
            if not any(k in low for k in keys):
                continue
            hits, last = [], -99
            for m in rx.finditer(text):
                i = bisect.bisect_right(starts, m.start()) - 1
                if i <= last + a.ctx * 2 or lines[i].startswith('## Стр'):
                    continue
                lo, hi = max(0, i - a.ctx), min(len(lines), i + a.ctx + 1)
                snip = ' '.join(x.strip() for x in lines[lo:hi] if x.strip() and not x.startswith('## Стр'))
                hits.append(f'- стр. {pages[i]}: {snip[:900]}')
                last = i
                if len(hits) >= a.max:
                    break
            if hits:
                block.append(f'### {book}\n' + '\n'.join(hits))
        found += bool(block)
        res.append(title + '\n\n' + ('\n\n'.join(block) if block else '_в книгах не найдено_'))
    open(a.out, 'w', encoding='utf-8', newline='\n').write('\n\n'.join(res) + '\n')
    print(f'Мест: {len(targets)}, найдено в книгах: {found}; выписки — {a.out}')


if __name__ == '__main__':
    main()
