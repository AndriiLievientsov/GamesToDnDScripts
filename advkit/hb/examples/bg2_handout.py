"""PDF для печати Части II: экраны глав, письма, испытания Ада, карточки снов, Метки и финала, карты для игроков. Тексты — дословно из книги."""
import re, os, json
CH = '/home/claude/s6/data/text/chapters/bg2/'
C = 'https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/bg2/'
def rd(f): return open(CH + f, encoding='utf-8').read()
def desc_after(t, lead, n=1):
    i = t.index(lead); out = []
    for m in re.finditer(r'\{\{descriptive\n(.*?)\n\}\}', t[i:], re.S):
        out.append(m.group(1).strip())
        if len(out) == n: break
    return out
def lst(t, lead):
    L = t.split('\n'); i = next(k for k, l in enumerate(L) if lead in l); out = []
    for l in L[i + 1:]:
        if l.startswith('- '): out.append(l[2:].rstrip(';.'))
        elif out: break
    return out
def intro(f):
    t = rd(f); a = t.index('## Вступление'); b = t.index('\n### ', a)
    return [m.group(1).strip() for m in re.finditer(r'\{\{descriptive\n(.*?)\n\}\}', t[a:b], re.S)]
CHAP = [('02_ПРОЛОГ.md', 'Пролог'), ('03_ГЛАВА_1.md', 'Глава 1'), ('04_ГЛАВА_2.md', 'Глава 2'), ('05_ГЛАВА_3.md', 'Глава 3'),
        ('06_ГЛАВА_4.md', 'Глава 4'), ('07_ГЛАВА_5.md', 'Глава 5'), ('08_ГЛАВА_6.md', 'Глава 6'), ('09_ГЛАВА_7.md', 'Глава 7'),
        ('10_ГЛАВА_8.md', 'Глава 8'), ('11_ГЛАВА_9.md', 'Глава 9')]
g1, g3, g6, g9 = rd('03_ГЛАВА_1.md'), rd('05_ГЛАВА_3.md'), rd('08_ГЛАВА_6.md'), rd('11_ГЛАВА_9.md')
LET = [('Письмо из Врат: оба герцога живы', 'Глава 1 (1.4)', desc_after(g1, 'Оба герцога живы:\n\n{{descriptive')[0]),
       ('Письмо из Врат: жив один', 'Глава 1 (1.4)', desc_after(g1, 'Жив один — пишет тот, кто жив:')[0]),
       ('Письмо из Врат: оба погибли', 'Глава 1 (1.4)', desc_after(g1, 'Оба погибли — пишет Эльтан')[0]),
       ('Указ Совета Шести (ветка D)', 'Глава 1 (1.4)', desc_after(g1, 'D — указ, который читает глашатай:')[0])]
SKY = lst(g1, 'Строка о Скай — в конец письма')
TRIALS = [(k, desc_after(g6, f'**{k}:**')[0]) for k in ('Гордыня', 'Гнев', 'Жадность', 'Эгоизм', 'Страх')]
DREAMS = [('Пробуждение IV', lst(g1, 'Личные детали — по одной на игрока')), ('Сон · Спеллхолд', lst(g3, 'Личные детали — по одной на игрока'))]
intro_t = rd('01_ВВЕДЕНИЕ_ДЛЯ_МАСТЕРА.md')
otk = re.search(r'каждый носитель получает один Кровный отклик: (.*?)\. Дар крови', intro_t).group(1)
MARK = [('Метка · Глава 1', desc_after(g1, 'Текст карточки, один для всех:')[0]),
        ('Метка · Глава 3', 'Метка болит, но молчит.'),
        ('Пробуждение V', desc_after(g6, 'Текст карточки «Пробуждение V», один для всех:')[0])]
FIVE = ['Илласера', 'Яга-Шура', 'Сендай', 'Абазигал', 'Балтазар']
FIN = [('Смертный', desc_after(g9, 'Карточка — «смертный»:')[0]), ('Добрый бог', desc_after(g9, 'Карточка — «добрый бог»:')[0]),
       ('Злой бог', desc_after(g9, 'Карточка — «злой бог»:')[0])]
CSS = open('/home/claude/s6/tools/bg1_handout.py', encoding='utf-8').read().split('CSS = r"""')[1].split('"""')[0]
P = []
P.append("""{{titlePage}}

# Врата Балдура · Тени Амна и Трон Баала
{{tsub
Материалы для печати: экраны глав, письма, испытания, карточки игроков, карты для игроков
}}

{{credits
##### Как печатать
Формат A4, масштаб 100% («фактический размер»), фон включён. Экраны глав, письма и испытания — вырежьте и отдайте игрокам или положите на стол, когда читаете их вслух. Карточки — 63×88 мм, по 9 на лист: разрежьте по пунктиру. Карты для игроков — без номеров сцен и ключей мастера.

##### Карточки
Карточки снов: у каждого игрока своя деталь, раздайте во время сна вместе с общим текстом из книги. Карточки Метки — по одной каждому носителю в момент, указанный в книге. Кровный отклик — после победы над каждым из Пятёрки, по одной каждому носителю. Карточки финального выбора — только после ответа игрока (Глава 9).

##### Состав
Экраны глав (вступления Пролога и глав) — 19. Письма из Врат — 3 и указ (ветка D), строки о Скай — 3. Испытания Ада — 5. Карточки снов — 2 сна по 6 деталей. Карточки Метки — 3 момента по 6 копий. Кровный отклик — 5 × 6. Финальный выбор — 3 × 6. Карты для игроков — 5.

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
    for k, b in enumerate(intro(f)): scr.append((f'Экран главы · {n}' + (f' ({k + 1})' if len(intro(f)) > 1 else ''), n, b))
pages(scr)
pages(LET + [('Строка о Скай Сильвершилд', 'Глава 1 (1.4) — в конец письма, по [Ф: Скай]', '\n\n'.join(SKY))])
pages([(f'Испытание: {k}', 'Глава 6 (6.3)', b) for k, b in TRIALS])
cards = []
for t, ds in DREAMS:
    for d in ds: cards.append((t, d[:1].upper() + d[1:] + '.', ''))
for t, x in MARK:
    for _ in range(6): cards.append((t, x, ''))
for nm in FIVE:
    for _ in range(6): cards.append((f'Кровный отклик · {nm}', otk[:1].upper() + otk[1:] + '.', ''))
for t, x in FIN:
    for _ in range(6): cards.append((f'Финал · {t}', x, ',long'))
for i in range(0, len(cards), 9):
    P.append('{{cards\n' + '\n'.join(f"{{{{card{c}\n##### {t}\n{x}\n}}}}" for t, x, c in cards[i:i + 9]) + '\n}}\n')
for f, a in [('102_map_route.jpg', 'Амн и Тетир'), ('101_map_athkatla.jpg', 'Аткатла'), ('120_pmap_brynnlaw.jpg', 'Бриннлоу'),
             ('121_pmap_saradush.jpg', 'Сарадуш'), ('122_pmap_amkethran.jpg', 'Амкетран')]:
    P.append(f"![Карта для игроков: {a}]({C}{f}){{position:absolute,top:0,left:0,width:100%,height:100%,object-fit:contain}}\n")
md = '\n\\page\n\n'.join(P)
O = '/home/claude/s6/out/handout/'
open(O + 'bg2_handout_local.md', 'w', encoding='utf-8').write('<style>\n' + CSS + '</style>\n\n' + md)
META = '```metadata\ntitle: Врата Балдура — Тени Амна и Трон Баала (Часть II) v4.0 — материалы для печати\nrenderer: V3\ntheme: 5ePHB\nlang: ru\n```\n\n'
open(O + 'Врата_Балдура_II_Тени_Амна_и_Трон_Баала_v4.0_Раздатка_Homebrewery.txt', 'w', encoding='utf-8').write(META + '```css\n' + CSS + '```\n\n' + md)
open(O + 'Врата_Балдура_II_Тени_Амна_и_Трон_Баала_v4.0_Раздатка_Homebrewery_для_вставки.txt', 'w', encoding='utf-8').write('<style>\n' + CSS + '</style>\n\n' + md)
print(len(P), 'pages;', len(cards), 'cards;', len(scr), 'screens')
