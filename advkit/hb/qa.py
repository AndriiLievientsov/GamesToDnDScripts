"""QA главы: python3 qa.py <name> <en_from> <en_to>  (страницы PDF EN 0)"""
import re, sys, json, collections, subprocess, glob
import pymorphy3
m = pymorphy3.MorphAnalyzer()
SCR = '/home/claude/s6/data'
name, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
src = sys.argv[4] if len(sys.argv) > 4 else f'{SCR}/src/0/Dragon of Ice Peak..pdf'
brew = open(f'/home/claude/s6/out/{name}/{name}.md', encoding='utf-8').read()
txt = re.sub(r'!\[[^\]]*\]\([^)]*\)\{[^}]*\}|\{\{[a-zA-Z,]+|\}\}', ' ', brew)

# корпус всей книги — для отсева повторяющихся имён
corpus = collections.Counter()
for f in glob.glob(f'{SCR}/text/*.md'):
    corpus.update(w.lower() for w in re.findall(r'[А-Яа-яЁё]+', open(f, encoding='utf-8').read()))
unk = collections.Counter()
for w in re.findall(r'[А-Яа-яЁё]+(?:-[А-Яа-яЁё]+)?', txt):
    for part in w.split('-'):
        lw = part.lower()
        if len(lw) < 3 or m.word_is_known(lw):
            continue
        if corpus[lw] >= 4:   # повторяющиеся названия/термины мира
            continue
        unk[part] += 1

en = subprocess.run(['pdftotext', '-f', str(a), '-l', str(b), src, '-'], capture_output=True, text=True).stdout
en = en.replace('l', 'l')
def cnt(pat, s, f=lambda g: g):
    return collections.Counter(f(x) for x in re.findall(pat, s))
pairs = {
    'Сл/DC': (cnt(r'Сл\s*(\d+)', txt), cnt(r'DC\s*(\d+)', en)),
    'кубы': (cnt(r'(\d+)к(\d+)', txt, lambda g: f'{g[0]}d{g[1]}'), cnt(r'(\d+)\s?d\s?(\d+)', en, lambda g: f'{g[0]}d{g[1]}')),
    'хиты': (cnt(r'(\d+)\s+(?:очк\w+\s+)?(?:здоровья|прочности)', txt), cnt(r'(\d+)\s+hit points', en)),
    'монеты': (cnt(r'(\d+)\s*(?:зм|см|мм|эм|пм)\b', txt), cnt(r'(\d+)\s*(?:gp|sp|cp|ep|pp)\b', en)),
    'КД/AC': (cnt(r'КД\s*(\d+)', txt), cnt(r'AC\s*(\d+)', en)),
}
rep = {'unknown': unk.most_common(), 'numbers': {}}
for k, (r, e) in pairs.items():
    rep['numbers'][k] = {'только RU': dict(r - e), 'только EN': dict(e - r)}
json.dump(rep, open(f'/home/claude/s6/out/{name}/qa.json', 'w'), ensure_ascii=False, indent=1)
print('НЕИЗВЕСТНЫЕ:', ', '.join(f'{w}({c})' for w, c in unk.most_common()))
for k, v in rep['numbers'].items():
    if v['только RU'] or v['только EN']:
        print(k, v)
