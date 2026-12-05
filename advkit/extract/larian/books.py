"""Книги, письма, записки, газеты, эпилог-письма BG3 -> md/tsv (RU/EN).
Тексты: Mods/*/Localization/*.lsf (BookId -> handle). Названия: шаблоны предметов (OnUsePeaceActions/BookId)."""
import os, sys, glob, re, collections
sys.path.insert(0, os.path.dirname(__file__))
from lsf import read_lsf, walk
from loca import read_loca
U = os.path.expanduser('~/mnt/Claude/BG3_распаковка'); G = U+'/gustav'
OUT = os.path.expanduser('~/mnt/TTRPG novelization/01 Балдур Адаптация/_данные_игры_BG3/Книги_и_письма')
ru = read_loca(U+'/loc/Localization/Russian/russian.loca'); en = read_loca(U+'/loc/Localization/English/english.loca')
title = {}
tpl_files = glob.glob(G+'/**/RootTemplates/_merged.lsf', recursive=True) + glob.glob(G+'/**/Items/**/*.lsf', recursive=True)
for f in tpl_files:
    try: r = read_lsf(f)
    except Exception: continue
    lvl = f.split('/Levels/')[1].split('/')[0] if '/Levels/' in f else ''
    for n in walk(r):
        if n['id'] != 'GameObjects': continue
        bid = None
        for m in walk(n['children']):
            if 'BookId' in m['attrs']: bid = m['attrs']['BookId']; break
        if not bid: continue
        dn = n['attrs'].get('DisplayName'); h = dn[1] if isinstance(dn, tuple) else ''
        if bid not in title or (not title[bid][0] and ru.get(h)):
            title[bid] = (ru.get(h, ''), en.get(h, ''), n['attrs'].get('Name', ''), lvl)
        elif lvl and not title[bid][3]: title[bid] = title[bid][:3] + (lvl,)
os.makedirs(OUT, exist_ok=True)
allrows = []; idx = []
for f in sorted(glob.glob(G+'/Mods/*/Localization/*.lsf') + glob.glob(G+'/Public/*/Localization/*.lsf')):
    base = os.path.basename(f)[:-4]; mod = f.split('/')[-3]
    try: r = read_lsf(f)
    except Exception as e: print('ошибка', f, e); continue
    items = []
    for n in walk(r):
        a = n['attrs']
        if 'Content' in a and isinstance(a['Content'], tuple):
            h = a['Content'][1]; t = title.get(a.get('UUID',''), ('', '', '', ''))
            items.append((a.get('UUID',''), t, ru.get(h, ''), en.get(h, ''), a.get('Speaker','')))
    if not items: continue
    md = ['# %s (%s)' % (base, mod), '', 'Записей: %d. Заголовок — название предмета RU (EN), `ID книги`, место (уровень). Текст RU — дословно; ниже EN.' % len(items), '']
    for bid, t, r_, e_, spk in items:
        md.append('## %s (%s) — `%s`%s' % (t[0] or '—', t[1] or '—', bid, ' · ' + t[3] if t[3] else ''))
        md.append(''); md.append(r_.strip() or '—'); md.append('')
        if e_.strip(): md.append('> EN: ' + e_.strip().replace('\n', '\n> ')); md.append('')
        allrows.append((mod, base, bid, t[0], t[1], t[3], r_.replace('\n',' / ').replace('\t',' '), e_.replace('\n',' / ').replace('\t',' ')))
    open(os.path.join(OUT, '%s__%s.md' % (mod, base)), 'w', encoding='utf-8').write('\n'.join(md)); idx.append((mod, base, len(items)))
with open(OUT+'/_все_тексты.tsv', 'w', encoding='utf-8') as g:
    g.write('мод\tфайл\tID\tназвание_RU\tназвание_EN\tуровень\tRU\tEN\n')
    for r in allrows: g.write('\t'.join(r) + '\n')
with open(OUT+'/_Указатель.md', 'w', encoding='utf-8') as g:
    g.write('# Книги, письма, записки, газеты BG3\n\n| Мод | Файл | Записей |\n|---|---|---|\n')
    for m, b, n in idx: g.write('| %s | %s | %d |\n' % (m, b, n))
print('файлов', len(idx), 'текстов', len(allrows), 'с названием', sum(1 for r in allrows if r[3]))
