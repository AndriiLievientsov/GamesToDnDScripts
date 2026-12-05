"""Сравнение двух версий книги (брю или markdown): что изменилось, кроме вёрстки.

    python -m advkit.check.vdiff старая.txt новая.txt [--words]

Считает: слова текста (без разметки и ссылок), Сл N, флаги [Ф: …], статблоки («Опасность N»),
картинки, страницы (\\page). Печатает различия по каждому пункту; с --words — первые
расхождения текста по словам. Нужен, чтобы подтверждать «текст не менялся» одной строкой.
"""
import re, sys, collections, difflib

def norm(s):
    s = re.sub(r'```metadata.*?```|```css.*?```|<style>.*?</style>', '', s, flags=re.S)
    s = re.sub(r'!\[[^\]]*\]\([^)]*\)(\{[^}]*\})?', ' ', s)
    s = re.sub(r'\{\{[a-zA-Z0-9,:#%\-\. ]*\n?|\}\}|\\page|\\column|<[^>]+>|[*_#|]', ' ', s)
    return s

def stats(s):
    t = norm(s)
    return dict(
        words=re.findall(r'[\wёЁ’\'-]+', t),
        dc=collections.Counter(re.findall(r'Сл\s*(\d+)', t)),
        flags=collections.Counter(re.findall(r'\[Ф:\s*([^\]]+)\]', s)),
        cr=collections.Counter(re.findall(r'Опасность\s*([\d/]+)', t)),
        img=len(re.findall(r'!\[[^\]]*\]\(', s)),
        pages=len(re.findall(r'(?m)^\\page', s)) + 1)

def main(a, b, words=False):
    A, B = stats(open(a, encoding='utf-8').read()), stats(open(b, encoding='utf-8').read())
    print(f"слов: {len(A['words'])} → {len(B['words'])}; картинок: {A['img']} → {B['img']}; страниц (\\page): {A['pages']} → {B['pages']}")
    for k, name in [('dc', 'Сл'), ('flags', 'флаги'), ('cr', 'статблоки (Опасность)')]:
        d1, d2 = A[k] - B[k], B[k] - A[k]
        print(f"{name}: {sum(A[k].values())} → {sum(B[k].values())}" + ('' if not (d1 or d2) else f"; ушло {dict(d1)}; пришло {dict(d2)}"))
    if words:
        sm = difflib.SequenceMatcher(None, A['words'], B['words'], autojunk=False)
        n = 0
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != 'equal':
                print(f"  {op}: «{' '.join(A['words'][i1:i2])[:120]}» → «{' '.join(B['words'][j1:j2])[:120]}»"); n += 1
                if n >= 40: print('  …'); break

if __name__ == '__main__':
    x = [v for v in sys.argv[1:] if not v.startswith('--')]
    main(x[0], x[1], '--words' in sys.argv)
