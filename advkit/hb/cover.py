"""python3 cover.py <книга>. Сверка главы RU-md с текстом PDF перевода по страницам: что есть в PDF и нет в главе (и наоборот)."""
import re, sys, glob, os, subprocess
RU = '/home/claude/s6/data/src/Essential Kit 2019.pdf'
def page(p):
    return subprocess.run(['pdftotext', '-f', str(p), '-l', str(p), RU, '-'], capture_output=True, text=True).stdout
CH = '/home/claude/s6/data/text/chapters/'
book = sys.argv[1]
def norm(s):
    s = s.lower().replace('ё', 'е')
    return ' '.join(re.findall(r'[а-яa-z0-9]+', s))
def chunks(text, n=7):
    w = norm(text).split()
    return w
for f in sorted(glob.glob(CH + book + '/*.md')):
    t = open(f, encoding='utf-8').read()
    pages = sorted({int(x) for x in re.findall(r'RU p\.(\d+)', t)})
    if not pages: continue
    pdf = ''
    for p in range(pages[0], pages[-1] + 1):
        pdf += page(p) + '\n'
    tn = ' ' + norm(re.sub(r'<!--.*?-->', '', t)) + ' '
    pn = ' ' + norm(pdf) + ' '
    # PDF-строки (склеенные в абзацы), отсутствующие в главе
    paras = re.split(r'\n\s*\n', pdf)
    miss = []
    for para in paras:
        w = norm(para).split()
        if len(w) < 6: continue
        # окна по 6 слов
        bad = [i for i in range(0, len(w) - 5) if ' ' + ' '.join(w[i:i+6]) + ' ' not in tn]
        if len(bad) > max(2, (len(w) - 5) * 0.5):
            miss.append(' '.join(w)[:300])
    extra = []
    for para in re.split(r'\n\s*\n', re.sub(r'<!--.*?-->', '', t)):
        w = norm(para).split()
        if len(w) < 6: continue
        bad = [i for i in range(0, len(w) - 5) if ' ' + ' '.join(w[i:i+6]) + ' ' not in pn]
        if len(bad) > max(2, (len(w) - 5) * 0.5):
            extra.append(' '.join(w)[:300])
    print(f'=== {os.path.basename(f)} RU {pages[0]}-{pages[-1]}: нет в главе {len(miss)}, нет в PDF {len(extra)}')
    for m in miss: print('  - PDF:', m)
    for m in extra: print('  + MD :', m)
