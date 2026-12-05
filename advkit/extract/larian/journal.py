"""Журнал квестов BG3: quest_prototypes.lsx + objective_prototypes.lsx -> md и tsv (RU/EN)."""
import os, sys, re, pickle, collections
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__))
from loca import read_loca
U = os.path.expanduser('~/mnt/Claude/BG3_распаковка'); J = U+'/gustav/Mods/GustavDev/Story/Journal/'
OUT = os.path.expanduser('~/mnt/TTRPG novelization/01 Балдур Адаптация/_данные_игры_BG3')
ru = read_loca(U+'/loc/Localization/Russian/russian.loca'); en = read_loca(U+'/loc/Localization/English/english.loca')
M = pickle.load(open(U+'/maps.pkl','rb'))
def attrs(n): return {a.get('id'): (a.get('handle') or a.get('value')) for a in n.findall('attribute')}
cats = {}
for n in ET.parse(J+'questcategory_prototypes.lsx').iter('node'):
    if n.get('id') == 'QuestCategory':
        a = attrs(n); cats[a['CategoryID']] = (ru.get(a['Description'], ''), en.get(a['Description'], ''), int(a.get('SortingPriority', 0)))
objs = collections.defaultdict(list)
for n in ET.parse(J+'objective_prototypes.lsx').iter('node'):
    if n.get('id') == 'Objective':
        a = attrs(n); objs[a['QuestID']].append((a['ObjectiveID'], ru.get(a['Description'],''), en.get(a['Description'],'')))
quests = []
for n in ET.parse(J+'quest_prototypes.lsx').iter('node'):
    if n.get('id') != 'Quest': continue
    a = attrs(n); steps = []
    for s in n.iter('node'):
        if s.get('id') != 'QuestStep': continue
        b = attrs(s); fl = M['flags'].get(b.get('DialogFlagGUID',''), '')
        steps.append((b.get('ID',''), ru.get(b.get('Description',''),''), en.get(b.get('Description',''),''), b.get('DevComment',''), re.sub(r'^[0-9a-f-]{36}_','',fl), b.get('Objective','')))
    sub = [x.get('value') for x in n.iter('attribute') if x.get('id') == 'SubQuests' and x.get('value')]
    tabs = [x.get('value') for x in n.iter('attribute') if x.get('id') in ('QuestRewardTables','QuestRewardOptionalTables') and x.get('value')]
    quests.append(dict(id=a['QuestID'], cat=a.get('CategoryID',''), parent=a.get('ParentQuestID',''), ru=ru.get(a.get('QuestTitle',''),''),
                       en=en.get(a.get('QuestTitle',''),''), vis=a.get('QuestVisiblity'), steps=steps, sub=sub, tabs=tabs))
bycat = collections.defaultdict(list)
for q in quests: bycat[q['cat']].append(q)
md = ['# Журнал заданий BG3 (RU/EN)', '', 'Источник: Mods/GustavDev/Story/Journal/quest_prototypes.lsx, objective_prototypes.lsx; тексты — russian.loca / english.loca. '
      'Категория — раздел журнала. Шаг: ID — запись журнала RU / _EN_; «Ред.:» — комментарий разработчика (условие шага), «Флаг:» — флаг диалога, который открывает шаг.', '']
md.append('Всего заданий: %d, шагов: %d.' % (len(quests), sum(len(q['steps']) for q in quests))); md.append('')
for c in sorted(bycat, key=lambda c: (cats.get(c, ('', '', 99))[2], c)):
    cr, ce, _ = cats.get(c, ('', '', 0))
    md += ['## %s — %s (%s)' % (c, cr or '—', ce or '—'), '']
    for q in sorted(bycat[c], key=lambda q: q['id']):
        md.append('### %s (%s) — `%s`%s' % (q['ru'] or '—', q['en'] or '—', q['id'], ' · подзадание `%s`' % q['parent'] if q['parent'] else ''))
        if q['vis'] == 'false': md.append('_Скрытое (в журнале не показывается)_')
        if q['sub']: md.append('Подзадания: ' + ', '.join('`%s`' % x for x in q['sub']))
        if q['tabs']: md.append('Таблицы наград: ' + ', '.join(q['tabs']))
        for sid, r, e, dev, fl, ob in q['steps']:
            line = '- **%s** — %s' % (sid, r.replace('\n',' / ') or '—')
            if e: line += '  \n  _%s_' % e.replace('\n',' / ')
            ex = []
            if dev: ex.append('Ред.: ' + dev)
            if fl: ex.append('Флаг: ' + fl)
            if ex: line += '  \n  ' + ' · '.join(ex)
            md.append(line)
        if objs.get(q['id']):
            md.append('Цели на карте: ' + '; '.join('%s — %s' % (o[0].replace(q['id']+'_',''), o[1]) for o in objs[q['id']] if o[1]))
        md.append('')
open(OUT+'/Журнал_заданий.md', 'w', encoding='utf-8').write('\n'.join(md))
with open(OUT+'/Журнал_заданий.tsv', 'w', encoding='utf-8') as g:
    g.write('категория\tзадание\tназвание_RU\tназвание_EN\tшаг\tRU\tEN\tкомментарий\tфлаг\n')
    for q in quests:
        for sid, r, e, dev, fl, ob in q['steps']:
            g.write('\t'.join([q['cat'], q['id'], q['ru'], q['en'], sid, r.replace('\n',' / ').replace('\t',' '), e.replace('\n',' / ').replace('\t',' '), dev, fl]) + '\n')
print(len(quests), 'заданий', len(cats), 'категорий')
