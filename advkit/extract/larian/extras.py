"""Предметы и существа RU/EN (из шаблонов и уровней), сны (диалоги Хранителя снов / Daisy, сны в лагере), эпилог."""
import os, sys, pickle, collections, glob, re
sys.path.insert(0, os.path.dirname(__file__))
U = os.path.expanduser('~/mnt/Claude/BG3_распаковка')
OUT = os.path.expanduser('~/mnt/TTRPG novelization/01 Балдур Адаптация/_данные_игры_BG3')
names = pickle.load(open(U+'/names.pkl','rb'))
def lvlact(l):
    if l.startswith(('WLD','TUT','UND','CRE','PLA','DEN','GOB','FOR','HAG','CHA','Cre')): return 'Акт 1'
    if l.startswith(('SCL','MOO','COL','HAV','TWN','SHA','INT')): return 'Акт 2'
    if l.startswith(('BGO','CTY','LOW','IRN','WYR','END','RIV','UPP')): return 'Акт 3'
    return ''
for kind, fname in (('item', 'Предметы'), ('character', 'Существа')):
    agg = collections.OrderedDict()
    for k, o in names.items():
        if o['type'] != kind or not o['ru']: continue
        key = (o['ru'], o['en'])
        a = agg.setdefault(key, dict(desc_ru=o['dru'], desc_en=o['den'], levels=set(), names=set()))
        if o['level'] not in ('Templates', 'Globals'): a['levels'].add(o['level'])
        if not a['desc_ru'] and o['dru']: a['desc_ru'], a['desc_en'] = o['dru'], o['den']
        if len(a['names']) < 3: a['names'].add(o['name'])
    with open(OUT+'/%s_RU_EN.tsv' % fname, 'w', encoding='utf-8') as g:
        g.write('RU\tEN\tакты\tуровни\tописание_RU\tописание_EN\tвнутр_имена\n')
        for (r, e), a in sorted(agg.items()):
            acts = ','.join(sorted({lvlact(l) for l in a['levels']} - {''}))
            g.write('\t'.join([r, e, acts, ','.join(sorted(a['levels']))[:200], a['desc_ru'].replace('\n',' / ').replace('\t',' '), a['desc_en'].replace('\n',' / ').replace('\t',' '), ','.join(sorted(a['names']))]) + '\n')
    print(fname, len(agg))
# сны и эпилог — из готовых диалогов
import dialogs
def collect(rx, title, intro, path):
    fs = sorted(f for f in glob.glob(U+'/gustav/Mods/*/Story/Dialogs/**/*.lsj', recursive=True) if re.search(rx, f.split('/Dialogs/')[1]))
    md = ['# ' + title, '', intro, '', 'Диалогов: %d.' % len(fs), '']
    for f in fs:
        h, rows = dialogs.dump(f)
        if rows: md += ['_Папка: %s_' % os.path.dirname(f.split('/Dialogs/')[1])] + h
    open(OUT + '/' + path, 'w', encoding='utf-8').write('\n'.join(md)); print(path, len(fs))
collect(r'(Daisy|Dream|_SD_|SoloDreams|/CAMP_.*_SD)', 'Сны и Хранитель снов (Dream Guardian) — диалоги',
        '«Daisy» — внутреннее имя Хранителя снов (Dream Guardian / Гость); «_SD» — сольный сон в лагере (Solo Dream). Формат строк — как в «Диалоги/».', 'Сны.md')
collect(r'(Epilogue|EndGame/.*(Finale|Ending|Epilog)|_EPI_|HerosRevelry)', 'Эпилоги и финал — диалоги', 'Финал игры, концовки, эпилог «Празднество героев». Формат строк — как в «Диалоги/».', 'Эпилоги.md')
