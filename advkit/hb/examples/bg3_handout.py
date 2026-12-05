"""PDF для печати Части III: экраны глав, письма и записки, карточки снов и превращения, строки Семейного предания, карты для игроков. Тексты — дословно из книги."""
# ссылки на картинки — raw.githubusercontent.com: jsDelivr не отдаёт файлы репозитория больше 50 МБ (05.12.2026)
_RAW = lambda t: t.replace('https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/', 'https://raw.githubusercontent.com/AndriiLievientsov/DnDPicture/master/')
import re
CH = '/home/claude/s6/data/text/chapters/bg3/'
C = 'https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/bg3/'
ALL = open('/home/claude/v35.txt', encoding='utf-8').read()
def rd(f): return open(CH + f, encoding='utf-8').read()
def desc_after(t, lead):
    i = t.index(lead); m = re.search(r'\{\{descriptive\n(.*?)\n\}\}', t[i:], re.S); return m.group(1).strip()
def lst(t, lead):
    L = t.split('\n'); i = next(k for k, l in enumerate(L) if lead in l); out = []
    for l in L[i + 1:]:
        if l.startswith('- '): out.append(l[2:].rstrip(';.'))
        elif out: break
    return out
def intro(f):
    t = rd(f); a = t.index('## Вступление'); b = t.index('\n### ', a)
    return [m.group(1).strip() for m in re.finditer(r'\{\{descriptive\n(.*?)\n\}\}', t[a:b], re.S)]
CHAP = [('02_ПРОЛОГ.md', 'Пролог')] + [(f'{i+2:02d}_ГЛАВА_{i}.md', f'Глава {i}') for i in range(1, 16)] + [('18_ФИНАЛ.md', 'Финал')]
LET = [('Надорванная записка из сундука Каги', 'Глава 1 · П-1.2', 'Надорванная записка из сундука Каги:'),
       ('Письмо к Каге', 'Глава 2 · П-2.9', 'Письмо к Каге:'),
       ('Поэма на стене за святилищем', 'Глава 3', 'Поэма на стене за святилищем'),
       ('Послание Ролана', 'Глава 6', 'Послание Ролана — приколото ножом к стойке:'),
       ('Запись из дневника Кетерика', 'Глава 7 · П-7.5', 'Запись из дневника Кетерика:'),
       ('Письмо Мелодии', 'Глава 7 · П-7.5', 'Письмо Мелодии:'),
       ('Список, найденный в туннелях', 'Глава 14 (14.2)', 'Список, найденный в туннелях:'),
       ('Записка с тела культиста', 'Приложение П', 'Записка с тела культиста:')]
LET = [(a, b, desc_after(ALL, c)) for a, b, c in LET]
g3, g6, g15 = rd('05_ГЛАВА_3.md'), rd('08_ГЛАВА_6.md'), rd('17_ГЛАВА_15.md')
DREAMS = [('Сон · Страж (Глава 3)', desc_after(g3, 'Общий сон, всем:'), lst(g3, 'Личные детали — по одной на игрока')),
          ('Сон · Страж (Глава 6)', desc_after(g6, 'Общий сон, всем:'), lst(g6, 'Личные детали — по одной на игрока'))]
TRANS = desc_after(g15, 'Карточка — тому, кто проходит превращение')
zh = rd('25_ПРИЛОЖЕНИЕ_Ж.md'); a = zh.index('#### Строки Семейного предания'); b = zh.index('\n#### ', a + 10) if '\n#### ' in zh[a + 10:] else len(zh)
LEG = []
for row in re.findall(r'(?m)^\| \*\*(.+?)\*\* \| (.+?) \| (.+?) \|$', zh[a:b]):
    if not row[1].lstrip().startswith('«'): continue   # строка-отсылка («выдай строку …»), не текст предания
    for q in re.findall(r'«([^»]+(?:«[^»]*»[^»]*)*)»', row[1]):
        LEG.append((row[0].replace('**', ''), q))
intro_t = rd('01_ВВЕДЕНИЕ_ДЛЯ_МАСТЕРА.md'); i = intro_t.index('| к6 | Последнее, что вы помните до Наутилоида |')
TAKEN = re.findall(r'(?m)^\| \*\*\d\*\* \| (.+?) \|$', intro_t[i:i + 2000])
CSS = open('/home/claude/s6/tools/handout_css.css', encoding='utf-8').read()
P = []
P.append("""{{titlePage}}

# Врата Балдура · Кровь и Личинка
{{tsub
Материалы для печати: экраны глав, письма и записки, карточки игроков, карты для игроков
}}

{{credits
##### Как печатать
Формат A4, масштаб 100% («фактический размер»), фон включён. Экраны глав, письма и записки — вырежьте и отдайте игрокам или положите на стол, когда читаете их вслух. Карточки — 63×88 мм, по 9 на лист: разрежьте по пунктиру. Карты для игроков — без номеров сцен и ключей мастера.

##### Карточки
Карточки снов: общий текст сна читает мастер (он есть в книге и на карточке), у каждого игрока своя деталь. Строки Семейного предания — по одной на игрока на Сессии 0, по значению флага Частей I–II (приложение Ж). «Как вас взяли» — к6 или выбор игрока (Введение). Карточка превращения — только тому, кто проходит цереморфоз (Глава 15). Карточки предметов — отдайте игроку вместе с предметом: на карточке иконка, название и свойства.

##### Состав
Экраны глав (вступления Пролога, глав и Финала). Письма и записки — 8. Сны Стража — 2 × 6 деталей. Строки Семейного предания. «Как вас взяли» — 6. Превращение — 1. Карточки предметов — 27. Карты для игроков.

{{fcp
Это неофициальный фанатский материал, разрешённый Политикой фанатского контента (Fan Content Policy). Не одобрен и не поддерживается Wizards of the Coast. Часть использованных материалов принадлежит Wizards of the Coast. ©Wizards of the Coast LLC.
}}
}}
""")
def block(t, src, b):
    paras = [p.strip() for p in b.split('\n\n') if p.strip()]
    return f"### {t}\n{{{{lsrc\n{src}\n}}}}\n{{{{letter\n" + '\n\n'.join(paras) + "\n}}\n"
def pages(items, cap=2200):
    pg, used = [], 0
    for t, s, b in items:
        if pg and used + len(b) > cap: P.append('{{letters\n' + '\n'.join(pg) + '}}\n'); pg, used = [], 0
        pg.append(block(t, s, b)); used += len(b) + 150
    if pg: P.append('{{letters\n' + '\n'.join(pg) + '}}\n')
scr = []
for f, n in CHAP:
    try: its = intro(f)
    except ValueError: its = []
    for k, b in enumerate(its): scr.append((f'Экран главы · {n}' + (f' ({k + 1})' if len(its) > 1 else ''), n, b))
pages(scr)
pages(LET)
pages([(t, 'общий сон, всем', s) for t, s, _ in DREAMS])
cards = []
for t, s, ds in DREAMS:
    for d in ds: cards.append((t, d[:1].upper() + d[1:] + '.', ''))
for k, x in LEG: cards.append(('Семейное предание', '«' + x + '»', ''))
for n, x in enumerate(TAKEN, 1): cards.append((f'Как вас взяли · {n}', x + '.', ''))
cards.append(('Превращение', TRANS, ',long'))
for i in range(0, len(cards), 9):
    P.append('{{cards\n' + '\n'.join(f"{{{{card{c}\n##### {t}\n{x}\n}}}}" for t, x, c in cards[i:i + 9]) + '\n}}\n')
import json as _j
_IT = [r for r in _j.load(open('/home/claude/m2/item_rows.json', encoding='utf-8')) if not r[1].startswith('Сюжетн') and not r[1].endswith(' зм')]
_ic = []
# карточки игрока без пометок мастера (решение автора, 05.12.2026); в книге (Е.1) текст прежний
_CARD = {'Клинок угнетённых душ': 'Длинный меч +1, +1к4 урона психической энергией',
         'Рогатый шлем, Меч Хаоса': 'Шлем: тёмное зрение 60 фт. и преимущество на спасброски от испуга. Меч Хаоса: двуручный меч +1; первым попаданием за ход владелец восстанавливает 2 хита',
         'Кольцо джинна': 'Как камень удачи (Руководство Мастера): +1 к проверкам характеристик и спасброскам, требуется настройка',
         'Клинок «Вечное пламя»': 'Двуручный меч, магический; доп. 1к6 урона огнём'}
for nm, tx, ico in _IT:
    tx = _CARD.get(nm, tx)
    nm = re.sub(r'\s*\[[^\]]*\]', '', nm)
    _ic.append(f"{{{{card\n##### {nm}\n![]({C}icons/{ico}.png){{width:32mm,display:block,margin-left:auto,margin-right:auto,margin-bottom:2mm}}\n{tx}\n}}}}")
for i in range(0, len(_ic), 9):
    P.append('{{cards\n' + '\n'.join(_ic[i:i + 9]) + '\n}}\n')
PM = [('009_map_adventure.jpg', 'приключение'), ('120_pmap_emerald-grove-v2.jpg', 'Изумрудная роща'), ('121_pmap_village-wetlands-v2.jpg', 'Вымершая деревня и болота'),
      ('122_pmap_goblin-camp.jpg', 'Лагерь гоблинов'), ('123_pmap_underdark.jpg', 'Подземье'), ('124_pmap_last-light-v3.jpg', '«Последний свет»'),
      ('125_pmap_reithwin-v3.jpg', 'Рейтвин'), ('127_pmap_rivington.jpg', 'Ривингтон'), ('126_pmap_lower-city.jpg', 'Нижний город')]
for f, a in PM:
    rot = f.startswith('009') or 'lower' in f or f.startswith('121') or f.startswith('127')
    st = '{position:absolute,width:296.8mm,height:210mm,left:-43.4mm,top:43.4mm,transform:rotate(90deg),object-fit:contain}' if rot else '{position:absolute,top:0,left:0,width:100%,height:100%,object-fit:contain}'
    P.append(f"![Карта для игроков: {a}]({C}{f}){st}\n")
md = '\n\\page\n\n'.join(P)
O = '/home/claude/s6/out/handout/'; import os; os.makedirs(O, exist_ok=True)
open(O + 'bg3_handout_local.md', 'w', encoding='utf-8').write('<style>\n' + CSS + '</style>\n\n' + md)
META = '```metadata\ntitle: Врата Балдура — Кровь и Личинка (Часть III) v4.6 — материалы для печати\nrenderer: V3\ntheme: 5ePHB\nlang: ru\n```\n\n'
open(O + 'Врата_Балдура_III_Кровь_и_Личинка_v4.6_Раздатка_Homebrewery.txt', 'w', encoding='utf-8').write(_RAW(META + '```css\n' + CSS + '```\n\n' + md))
open(O + 'Врата_Балдура_III_Кровь_и_Личинка_v4.6_Раздатка_Homebrewery_для_вставки.txt', 'w', encoding='utf-8').write(_RAW('<style>\n' + CSS + '</style>\n\n' + md))
print(len(P), 'pages;', len(cards), 'cards;', len(scr), 'screens;', len(LEG), 'legend;', len(TAKEN), 'taken')
