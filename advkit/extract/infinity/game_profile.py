# Профиль игры для скриптов извлечения (Infinity Engine EE: BG1 EE, BG2 EE).
# Выбор: переменная окружения IE_PROFILE=BG1EE|BG2EE (по умолчанию BG2EE).
# Путь к игре — IE_GAME (иначе первый существующий из списка ниже).
# Папка результата — IE_OUT (иначе ./out рядом со скриптами).
import os
HERE=os.path.dirname(os.path.abspath(__file__))
PROFILES={
 'BG1EE':dict(
    label='BG1 EE',
    game=["~/mnt/Baldur's Gate - Enhanced Edition", r"D:\Baldur's Gate - Enhanced Edition"],
    mod=['~/work/sod'],            # SoD: mod.key + lang (как в выгрузке Части I)
    tlk_root='mod',                 # dialog.tlk брать из папки mod
    # регионы задаются вручную (как в Части I)
    regions=[('01','Кендлкип',['AR2626']),('02','Гостиница «Дружеская рука»',['AR2300']),
      ('03','Берегост и Храм Утренней Песни',['AR3300','AR3400']),
      ('04','Нашкель, карнавал и шахты Нашкеля',['AR4800','AR4900','AR5400']),
      ('05','Лагерь бандитов',['AR1900']),
      ('06','Клоаквуд и шахты Клоаквуда',['AR1600','AR1700','AR1800','AR2100','AR2200']),
      ('07','Врата Балдура','AR0100 AR0200 AR0300 AR0400 AR0600 AR0700 AR0800 AR0900 AR1100 AR1200 AR1300'.split()),
      ('08','Сказание о Побережье Меча — Борода Улгота, острова, Башня Дурлага',['AR0500','AR1000','AR1008'])],
    city_region='07', city_name='Врата Балдура',
    city='AR0100 AR0200 AR0300 AR0400 AR0600 AR0700 AR0800 AR1100 AR1200 AR1300'.split(),
    wild_maps=['WORLDMAP'],         # карты мира, области которых без региона идут в «Дикие земли»
    bp_map='WORLDM25',              # Чёрные Ямы
    tutorial_prefix='TT',
    man={'AR0224':'Канализация Врат Балдура','AR0225':'Канализация Врат Балдура','AR0226':'Канализация Врат Балдура',
     'AR0900':'Перекрёсток Змия (мост у Врат Балдура)','AR2000':'Галликин (деревня полуросликов)','AR4700':'Окрестности поселения ксвартов',
     'AR1008':'Ледяной остров','AR5300':'Облачные Вершины','AR2700':'Прибрежная дорога у Кендлкипа','AR2800':'Прибрежный путь (перекрёсток у «Дружеской руки»)'},
    chapters=range(0,12), dreams=range(2,8),
    comp_stems='AJANT ALORA BRANW CORAN DORN DYNAH EDWIN ELDOT FALDO GARRI IMOEN JAHEI KAGAI KHALI KIVAN MINSC MONTA NEERA QUAYL RASAA SAFAN SHART SKIE TIAX VICON XANNN XAN XZAR YESLI BAELO'.split(),
    comp_strict=False,
 ),
 'BG2EE':dict(
    label='BG2 EE',
    game=["~/mnt/Baldur's Gate II - Enhanced Edition", r"D:\Baldur's Gate II - Enhanced Edition"],
    mod=[], tlk_root='game',
    # регионы строятся сами: каждая точка карт мира (WORLDMAP — Тени Амна, WORLDM25 — Трон Баала)
    # становится регионом, интерьеры привязываются по переходам. Ручные группы — ниже (код области -> группа).
    regions=None,
    auto_maps=['WORLDMAP','WORLDM25'],
    group={},                       # напр. {'AR0300':'Аскатла','AR0400':'Аскатла'} — склеить точки карты в один регион
    # области без точки на карте мира: ручные регионы (код, название, области) и привязка к существующему региону по названию
    extra=[('00','Тюрьма Иреникуса (Пролог)',['AR0601','AR0602','AR0603']),
           ('24','Ад (финал Теней Амна)',['AR2900','AR2901','AR2902','AR2903','AR2904','AR2905','AR2906']),
           ('25','Сны и видения',['AR0011','AR0012','AR0013','AR0014','AR0015','AR0016','AR0017','AR0018','AR0028','AR0083','AR2700']),
           ('26','Кат-сцены (похищение Имоен, Иреникус и Бодхи)',['AR0069','AR0070','AR0071','AR0072','AR0084','AR0085','AR0086','AR0087']),
           ('27','Встречи на отдыхе (случайные засады)',['AR0041','AR0042','AR0043','AR0044','AR0045','AR0046']),
           ('39','Карманное измерение (Трон Баала)',['AR4500']),
           ('40','Престол Баала (Трон Баала)',['AR6200'])],
    attach={'AR2208':'Андердарк','AR2209':'Андердарк'},
    # сюжетные диалоги спутников, которые выносятся в регион сюжета (остальные личные — в «Спутники»)
    prefer=['AR4500','AR2900'],   # если диалог звучит и здесь, и в другом месте — регион этой области
    force={'CSIREN':'Тюрьма Иреникуса (Пролог)','CSCOWL1':'Тюрьма Иреникуса (Пролог)','CSIMOEN':'Тюрьма Иреникуса (Пролог)','CSGAYL':'Тюрьма Иреникуса (Пролог)','PLAYER1':'Сны и видения','DREAMPC':'Сны и видения','IMOEN2':'Лечебница','MAZZY1':'Развалины храма','MAZZY5':'Трейдмит'},
    city_region=None, city=[],
    wild_maps=[], bp_map=None, tutorial_prefix=None,
    man={'AR0601':'Тюрьма Иреникуса, верхний уровень','AR0602':'Тюрьма Иреникуса, лаборатории и клетки','AR0603':'Тюрьма Иреникуса, выход (Теневые Воры, мефиты)',
     'AR2900':'Ад, центральный зал','AR2901':'Ад, испытание Жадности','AR2902':'Ад, испытание Гордыни','AR2903':'Ад, испытание Эгоизма',
     'AR2904':'Ад, испытание Страха','AR2905':'Ад, испытание Гнева (дракон)','AR2906':'Ад, логово Иреникуса',
     'AR0011':'Сон: Горион, Элминстер, Кхалид, Саревок','AR0012':'Сон: Имоен','AR0013':'Сон: Имоен','AR0014':'Сон: Иреникус, Бодхи, Саревок, Имоен',
     'AR0015':'Сон: Белт','AR0018':'Сон-видение','AR0028':'Видение: Баал, демон, Имоен','AR0083':'Сон: Иреникус и Бодхи','AR2700':'Сон: статуи и Убийца',
     'AR0070':'Кат-сцена: Волшебники в Рясах уводят Имоен','AR0071':'Кат-сцена: Иреникус и Теневые Воры','AR0072':'Кат-сцена: Иреникус, Бодхи и дроу',
     'AR4500':'Карманное измерение','AR6200':'Престол Баала'},
    chapters=range(0,13), dreams=range(0,13),
    # спутники SoA/ToB/EE: файлы вида AERIE, AERIEJ, AERIEP, BAERIE, AERIE25, AERIE25J, BAERIE25 …
    comp_stems='AERIE ANOMEN CERND EDWIN HAERDA IMOEN2 IMOEN JAHEIRA JAN KELDOR KORGAN MAZZY MINSC NALIA VALYGAR VICONI YOSHIMO SAREV DORN HEXXAT NEERA RASAAD WILSON'.split(),
    comp_strict=True,
 ),
}
NAME=os.environ.get('IE_PROFILE','BG2EE').upper()
P=PROFILES[NAME]
def _first(paths):
    for p in paths:
        p=os.path.expanduser(p)
        if os.path.isdir(p): return p
    return None
GAME=os.environ.get('IE_GAME') or _first(P['game'])
MOD=_first(P['mod']) if P['mod'] else None
OUT=os.environ.get('IE_OUT') or os.path.join(HERE,'out')
WORK=os.environ.get('IE_WORK') or os.path.join(HERE,'_work')   # pickle-кэш
os.makedirs(OUT,exist_ok=True); os.makedirs(WORK,exist_ok=True)
def W(name): return os.path.join(WORK,name)
LABEL=P['label']
if not GAME: raise SystemExit('Не найдена папка игры: задайте IE_GAME')
