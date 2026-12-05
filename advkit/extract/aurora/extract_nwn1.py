# -*- coding: utf-8 -*-
"""
extract_nwn1.py — выгрузка текстов Neverwinter Nights (EE) для проекта «Невервинтер».

Запуск:  python3 extract_nwn1.py <папка игры> <папка вывода> [--ru <русский dialog.tlk или .txt русификатора>]
         [--ru-patch <CSV-патч русификатора>] [--only Модуль1,Модуль2]

Файлы игры только читаются. Для каждого модуля кампании пишет:
  диалоги.md, журнал.md, предметы.md, существа.md, области.md, тексты.md
и сводные TSV по всем модулям (диалоги_строки.tsv, предметы.tsv, существа.tsv, области.tsv).
Если русского dialog.tlk нет, колонка RU пустая; номера строк TLK (#strref) сохраняются,
чтобы позже подставить русский текст тем же скриптом (--ru).
"""
import os
import re
import sys
import json
from collections import defaultdict, OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # для запуска отдельным скриптом
try:  # пакетом: python -m advkit.extract.aurora.extract_nwn1
    from .aurora import Game, Erf, Gff, Tlk, TwoDA, LocString, ext, EXT2TYPE, open_tlk
except ImportError:  # отдельным скриптом рядом с aurora.py
    from aurora import Game, Erf, Gff, Tlk, TwoDA, LocString, ext, EXT2TYPE, open_tlk  # noqa

CAMPAIGNS = OrderedDict([
    ('OC', ('Основная кампания (The Wailing Death)', [
        ('00_Пролог', 'Prelude'),
        ('01_Глава_1', 'Chapter1'),
        ('02_Глава_1_финал', 'Chapter1E'),
        ('03_Глава_2', 'Chapter2'),
        ('04_Глава_2_Лускан', 'Chapter2E'),
        ('05_Глава_3', 'Chapter3'),
        ('06_Глава_4', 'Chapter4'),
    ])),
    ('SoU', ('Shadows of Undrentide', [
        ('01_Глава_1', 'XP1-Chapter 1'),
        ('02_Интерлюдия', 'XP1-Interlude'),
        ('03_Глава_2', 'XP1-Chapter 2'),
    ])),
    ('HotU', ('Hordes of the Underdark', [
        ('01_Глава_1', 'XP2_Chapter1'),
        ('02_Глава_2', 'XP2_Chapter2'),
        ('03_Глава_3', 'XP2_Chapter3'),
    ])),
])

PALETTE_DESC = set()
LOW_INT = {'nw_d2_intl', 'x0_d2_intl', 'nw_d2_intl2'}
STD_COND = {
    'nw_d2_intn': '', 'nw_d2_intl': 'низкий Инт', 'nw_d2_inth': 'высокий Инт',
}


def L(x, tlk, ru=None):
    """(EN, RU, strref) для LocString."""
    if not isinstance(x, LocString):
        return (x or '', '', None)
    en = x.text(tlk, 0)
    r = ''
    if ru is not None and x.strref is not None and not (0 in x.subs and x.subs[0]):
        r = ru.get(x.strref)
    return (en, r, x.strref if not (0 in x.subs and x.subs[0]) else None)


def clean(s):
    return (s or '').replace('\r', '').strip()


def oneline(s):
    return re.sub(r'\s+', ' ', clean(s))


# ---------------------------------------------------------------- скрипты
class Scripts:
    def __init__(self, game, mod):
        self.g, self.mod = game, mod
        self.cache = {}

    def src(self, name):
        if not name:
            return None
        b = self.g.get(name, 'nss', (self.mod,))
        if not b:
            return None
        t = b.decode('cp1252', 'replace')
        t = re.sub(r'/\*.*?\*/', ' ', t, flags=re.S)
        t = re.sub(r'//[^\n]*', ' ', t)
        return t

    def cond(self, name):
        if not name:
            return ''
        key = ('c', name)
        if key in self.cache:
            return self.cache[key]
        if name.lower() in STD_COND:
            r = STD_COND[name.lower()]
        else:
            s = self.src(name)
            if s is None:
                r = name
            else:
                m = re.search(r'StartingConditional\s*\(\s*\)\s*\{(.*)\}', s, re.S)
                body = m.group(1) if m else s
                body = re.sub(r'\bGetPCSpeaker\(\)', 'PC', body)
                body = re.sub(r'\bOBJECT_SELF\b', 'NPC', body)
                body = oneline(body)
                if len(body) > 220:
                    body = body[:220] + '…'
                r = '%s: %s' % (name, body)
        self.cache[key] = r
        return r

    ACT = re.compile(r'(AddJournalQuestEntry|RemoveJournalQuestEntry|SetLocal(?:Int|String)|'
                     r'GiveGoldToCreature|TakeGoldFromCreature|GiveXPToCreature|RewardPartyXP|'
                     r'CreateItemOnObject|AddHenchman|RemoveHenchman|ChangeToStandardFaction|'
                     r'SetIsTemporaryEnemy|AdjustAlignment|StartNewModule|ActionJumpToObject|'
                     r'ActionStartConversation|SetPlotFlag|DestroyObject|AdjustReputation|'
                     r'SetCustomToken|ActionTakeItem|OpenStore|gplotAppraiseOpenStore|'
                     r'AssignCommand\s*\([^;]*?ActionAttack|ActionAttack)\s*\(([^;]*)')

    def act(self, name):
        if not name:
            return ''
        key = ('a', name)
        if key in self.cache:
            return self.cache[key]
        s = self.src(name)
        if s is None:
            r = name
        else:
            calls = []
            for m in self.ACT.finditer(s):
                c = oneline('%s(%s' % (m.group(1), m.group(2)))
                if len(c) > 90:
                    c = c[:90] + '…'
                if c not in calls:
                    calls.append(c)
                if len(calls) >= 5:
                    break
            r = name + (': ' + '; '.join(calls) if calls else '')
        self.cache[key] = r
        return r


# ---------------------------------------------------------------- 2DA-справочники
class Ref:
    def __init__(self, game, tlk):
        self.g, self.tlk = game, tlk
        self.t = {}

    def two(self, name):
        if name not in self.t:
            self.t[name] = self.g.twoda(name)
        return self.t[name]

    def name(self, table, row, col='Name', label='LABEL'):
        t = self.two(table)
        if not t:
            return str(row)
        v = t.get(row, col)
        if v and v.isdigit():
            s = self.tlk.get(int(v))
            if s:
                return s
        return t.get(row, label) or str(row)

    def baseitem(self, row):
        return self.name('baseitems', row, 'Name', 'label')

    def prop(self, p):
        """Свойство предмета словами (по itempropdef/iprp_*)."""
        try:
            pn = p.get('PropertyName')
            s = self.name('itempropdef', pn, 'Name', 'Label')
            ipd = self.two('itempropdef')
            sub_tab = ipd.get(pn, 'SubTypeResRef') if ipd else None
            st = p.get('Subtype')
            if sub_tab and st is not None:
                s += ': ' + self.name(sub_tab.lower(), st, 'Name', 'Label')
            ct = p.get('CostTable')
            cv = p.get('CostValue')
            cti = self.two('iprp_costtable')
            if cti and ct is not None and cv is not None and ct > 0:
                ctn = cti.get(ct, 'Name')
                if ctn:
                    s += ' ' + self.name(ctn.lower(), cv, 'Name', 'Label')
            return s
        except Exception as e:  # noqa
            return 'prop %r' % p.get('PropertyName')


# ---------------------------------------------------------------- модуль
class Module:
    def __init__(self, game, path, tlk, ru, ref):
        self.g, self.tlk, self.ru, self.ref = game, tlk, ru, ref
        self.erf = Erf(path)
        self.scr = Scripts(game, self.erf)
        self.ifo = Gff(self.erf.get('module', 'ifo')).root
        self.areas = OrderedDict()
        for a in self.ifo.get('Mod_Area_list', []):
            rr = a.get('Area_Name')
            are = self.erf.get(rr, 'are')
            git = self.erf.get(rr, 'git')
            if are is None:
                continue
            self.areas[rr.lower()] = (Gff(are).root, Gff(git).root if git else {})

    def gff(self, rr, t):
        b = self.erf.get(rr, t)
        if b is None:
            b = self.g.get(rr, t)
        return Gff(b).root if b else None

    def L(self, x):
        return L(x, self.tlk, self.ru)


def fmt_text(en, ru, sref):
    en = clean(en)
    out = '«%s»' % en.replace('\n', ' / ') if en else '[без текста]'
    if ru:
        out += ' | RU: «%s»' % clean(ru).replace('\n', ' / ')
    if sref is not None:
        out += ' `#%d`' % sref
    return out


# ---------------------------------------------------------------- выгрузка
def creatures_index(m):
    """Существа модуля: шаблоны + экземпляры в областях."""
    out = OrderedDict()
    places = defaultdict(set)
    insts = []
    for ar, (are, git) in m.areas.items():
        for c in git.get('Creature List', []):
            insts.append((ar, c))
    for rr in m.erf.of_type('utc'):
        u = m.gff(rr, 'utc')
        if u:
            out[rr] = u
    for ar, c in insts:
        rr = (c.get('TemplateResRef') or '').lower()
        places[rr].add(ar)
        if rr not in out:
            out[rr] = c
    return out, places


def creature_name(m, u):
    fn = m.L(u.get('FirstName'))[0]
    ln = m.L(u.get('LastName'))[0]
    return clean((fn + ' ' + ln))


def creature_name_ru(m, u):
    fn = m.L(u.get('FirstName'))[1]
    ln = m.L(u.get('LastName'))[1]
    return clean((fn + ' ' + ln))


def disp_name(m, u):
    """Имя для показа в диалогах: русское, если есть, иначе английское."""
    return creature_name_ru(m, u) or creature_name(m, u)


def RL(m, x):
    """Русский текст LocString, если есть, иначе английский."""
    en, ru, _ = m.L(x)
    return clean(ru) or clean(en)


def dump_dialogs(m, cre, places, lines_tsv, modkey):
    tlk = m.tlk
    # владельцы диалогов
    owners = defaultdict(list)
    tagname = {}
    for rr, u in cre.items():
        nm = disp_name(m, u)
        tag = (u.get('Tag') or '').lower()
        if tag and nm:
            tagname.setdefault(tag, nm)
        cv = (u.get('Conversation') or '').lower()
        if cv:
            owners[cv].append((nm or rr, rr))
    plc_owner = defaultdict(list)
    for ar, (are, git) in m.areas.items():
        for p in git.get('Placeable List', []) + git.get('Door List', []):
            cv = (p.get('Conversation') or '').lower()
            if cv:
                plc_owner[cv].append((m.L(p.get('LocName'))[0] or p.get('Tag'), ar))
        for c in git.get('Creature List', []):
            cv = (c.get('Conversation') or '').lower()
            if cv:
                owners[cv].append((disp_name(m, c) or c.get('Tag'), (c.get('TemplateResRef') or '').lower()))
    areaname = {ar: RL(m, are.get('Name')) for ar, (are, git) in m.areas.items()}

    def dlg_area(d):
        ars = set()
        for nm, rr in owners.get(d, []):
            ars |= places.get(rr, set())
        for nm, ar in plc_owner.get(d, []):
            ars.add(ar)
        return sorted(ars)

    dlgs = m.erf.of_type('dlg')
    groups = defaultdict(list)
    for d in dlgs:
        ars = dlg_area(d)
        key = areaname.get(ars[0], ars[0]) if ars else '~ без области (скрипты, общие)'
        groups[key].append(d)

    out = []
    stats = {'dlg': 0, 'npc': 0, 'pc': 0, 'lowint': 0}
    for g in sorted(groups):
        out.append('\n## Область: %s\n' % g)
        for d in sorted(groups[g]):
            gff = m.gff(d, 'dlg')
            if not gff:
                continue
            stats['dlg'] += 1
            E = gff.get('EntryList', [])
            R = gff.get('ReplyList', [])
            own = OrderedDict()
            for nm, rr in owners.get(d, []):
                own[nm] = 1
            for nm, ar in plc_owner.get(d, []):
                own['%s (объект)' % nm] = 1
            ars = dlg_area(d)
            out.append('### %s — %s' % (d, ', '.join(own) or 'владелец не найден'))
            if ars:
                out.append('Области: ' + ', '.join('%s (%s)' % (areaname.get(a, a), a) for a in ars))
            out.append('')
            seen_e, seen_r = set(), set()

            def spk(e):
                s = (e.get('Speaker') or '').lower()
                if not s:
                    return next(iter(own), 'NPC').replace(' (объект)', '')
                return tagname.get(s, s)

            def node_e(i, depth):
                e = E[i]
                pad = '  ' * min(depth, 24)
                en, ru, sref = m.L(e.get('Text'))
                extra = []
                if e.get('Script'):
                    extra.append('действие: ' + m.scr.act(e['Script']))
                if e.get('Quest'):
                    extra.append('журнал: %s → %s' % (e['Quest'], e.get('QuestEntry')))
                if e.get('Comment'):
                    extra.append('комм.: ' + oneline(e['Comment'])[:160])
                stats['npc'] += 1
                lines_tsv.append((modkey, d, 'E%d' % i, spk(e), sref, oneline(en), oneline(ru)))
                out.append('%s- **%s** [E%d]: %s%s' % (pad, spk(e), i, fmt_text(en, ru, sref),
                                                     (' _(' + ' | '.join(extra) + ')_') if extra else ''))
                seen_e.add(i)
                for ln in e.get('RepliesList', []):
                    act = ln.get('Active') or ''
                    if act.lower() in LOW_INT:
                        stats['lowint'] += 1
                        continue
                    ri = ln.get('Index')
                    c = m.scr.cond(act)
                    if ln.get('IsChild') or ri in seen_r:
                        out.append('%s  - ↪ R%d%s' % (pad, ri, (' _(если: %s)_' % c) if c else ''))
                        continue
                    node_r(ri, depth + 1, c)

            def node_r(i, depth, cond):
                if i >= len(R):
                    return
                r = R[i]
                pad = '  ' * min(depth, 24)
                en, ru, sref = m.L(r.get('Text'))
                extra = []
                if cond:
                    extra.append('если: ' + cond)
                if r.get('Script'):
                    extra.append('действие: ' + m.scr.act(r['Script']))
                if r.get('Quest'):
                    extra.append('журнал: %s → %s' % (r['Quest'], r.get('QuestEntry')))
                stats['pc'] += 1
                lines_tsv.append((modkey, d, 'R%d' % i, 'PC', sref, oneline(en), oneline(ru)))
                txt = fmt_text(en, ru, sref) if clean(en) else '[продолжить]'
                out.append('%s- _Игрок_ [R%d]: %s%s' % (pad, i, txt,
                                                      (' _(' + ' | '.join(extra) + ')_') if extra else ''))
                seen_r.add(i)
                for ln in r.get('EntriesList', []):
                    ei = ln.get('Index')
                    c = m.scr.cond(ln.get('Active') or '')
                    if ln.get('IsChild') or ei in seen_e:
                        out.append('%s  - ↪ E%d%s' % (pad, ei, (' _(если: %s)_' % c) if c else ''))
                        continue
                    if c:
                        out.append('%s  - _(если: %s)_' % (pad, c))
                    node_e(ei, depth + 1)

            for n, st in enumerate(gff.get('StartingList', [])):
                c = m.scr.cond(st.get('Active') or '')
                out.append('**Начало %d**%s' % (n + 1, (' _(если: %s)_' % c) if c else ''))
                ei = st.get('Index')
                if ei in seen_e:
                    out.append('- ↪ E%d' % ei)
                elif ei is not None and ei < len(E):
                    node_e(ei, 0)
            # недостижимые из стартов узлы
            rest = [i for i in range(len(E)) if i not in seen_e]
            if rest:
                out.append('**Прочие реплики NPC (не из начала)**')
                for i in rest:
                    if i not in seen_e:
                        node_e(i, 0)
            out.append('')
    return out, stats


def dump_journal(m):
    j = m.gff('module', 'jrl')
    out, n = [], 0
    if not j:
        return ['Журнала в модуле нет.'], 0
    for c in j.get('Categories', []):
        en, ru, sref = m.L(c.get('Name'))
        out.append('### %s (тег `%s`)%s' % (clean(en), c.get('Tag'), ('  RU: ' + ru) if ru else ''))
        meta = 'приоритет %s, XP %s' % (c.get('Priority'), c.get('XP'))
        if c.get('Comment'):
            meta += '; комм.: ' + oneline(c['Comment'])[:200]
        out.append(meta + '\n')
        for e in sorted(c.get('EntryList', []), key=lambda x: x.get('ID', 0)):
            en, ru, sref = m.L(e.get('Text'))
            out.append('- **%s**%s: %s' % (e.get('ID'), ' (конец)' if e.get('End') else '', fmt_text(en, ru, sref)))
            n += 1
        out.append('')
    return out, n


def icon_name(ref, u):
    bi = ref.two('baseitems')
    b = u.get('BaseItem')
    if not bi or b not in bi.rows:
        return '', ''
    ic = (bi.get(b, 'ItemClass') or '').lower()
    mt = bi.get(b, 'ModelType') or '0'
    if mt in ('0', '1'):
        return 'i%s_%03d' % (ic, u.get('ModelPart1', 0)), 'простая' if mt == '0' else 'слоёная (PLT)'
    if mt == '2':
        return ', '.join('i%s_%s_%03d' % (ic, p, u.get('ModelPart%d' % k, 0))
                         for k, p in ((1, 'b'), (2, 'm'), (3, 't'))), 'составная (3 части)'
    return 'ip_*  (броня: собирается из частей тела)', 'броня'


def dump_items(m, ref, icons, rows, modkey):
    out = ['| resref | Название EN | RU | Тип | Цена | Сюжет | Иконка (формат: где) |', '|---|---|---|---|---|---|---|']
    descs = []
    books = []
    for rr in m.erf.of_type('uti'):
        u = m.gff(rr, 'uti')
        if not u:
            continue
        en, ru, sref = m.L(u.get('LocalizedName'))
        bt = ref.baseitem(u.get('BaseItem'))
        icn, kind = icon_name(ref, u)
        loc = []
        for one in icn.split(', '):
            one = one.strip()
            if one.startswith('ip_'):
                break
            loc.append(icons.get(one, '?'))
        locs = '; '.join(sorted(set(loc)))
        d_id = clean(m.L(u.get('DescIdentified'))[0])
        d_un = clean(m.L(u.get('Description'))[0])
        r_id = clean(m.L(u.get('DescIdentified'))[1])
        r_un = clean(m.L(u.get('Description'))[1])
        props = [ref.prop(p) for p in u.get('PropertiesList', [])]
        out.append('| %s | %s | %s | %s | %s | %s | %s (%s: %s) |' % (rr, clean(en), ru, bt, u.get('Cost', ''),
                                                                       'да' if u.get('Plot') else '', icn, kind, locs))
        rows.append((modkey, rr, clean(en), ru, bt, u.get('Cost', ''), 'plot' if u.get('Plot') else '',
                     '; '.join(props), icn, locs, oneline(d_id or d_un), oneline(r_id or r_un)))
        if d_id or d_un or props:
            descs.append('### %s — %s\nТип: %s. Цена: %s.%s\n' % (rr, clean(en), bt, u.get('Cost', ''),
                                                                  (' Свойства: ' + '; '.join(props) + '.') if props else ''))
            if r_id or r_un:
                descs.append('RU: ' + (r_id or r_un) + '\n')
            if d_id:
                descs.append('EN: ' + d_id + '\n')
            if d_un and d_un != d_id:
                descs.append('_Неопознанный (EN):_ ' + d_un + '\n')
        bl = (ref.two('baseitems').get(u.get('BaseItem'), 'label') or '').lower() if ref.two('baseitems') else ''
        if ('book' in bl or (u.get('Plot') and len(d_id or d_un) > 150)) and (d_id or d_un):
            books.append((rr, clean(en), d_id or d_un, ru, r_id or r_un))
    return out + ['', '## Описания и свойства', ''] + descs, books


def dump_creatures(m, ref, cre, places, rows, modkey):
    areaname = {ar: RL(m, are.get('Name')) for ar, (are, git) in m.areas.items()}
    out = ['| resref | Имя EN | RU | Тег | Раса | Классы (ур.) | CR | Диалог | Где |', '|---|---|---|---|---|---|---|---|---|']
    for rr, u in cre.items():
        nm = creature_name(m, u)
        nm_ru = creature_name_ru(m, u)
        race = ref.name('racialtypes', u.get('Race'), 'Name', 'Label')
        cls = ', '.join('%s %s' % (ref.name('classes', c.get('Class'), 'Name', 'Label'), c.get('ClassLevel'))
                        for c in u.get('ClassList', []))
        cr = u.get('ChallengeRating')
        cr = ('%.1f' % cr).rstrip('0').rstrip('.') if isinstance(cr, float) else ''
        where = ', '.join(areaname.get(a, a) for a in sorted(places.get(rr, [])))
        out.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (rr, nm, nm_ru, u.get('Tag', ''), race, cls, cr,
                                                                     u.get('Conversation', ''), where))
        rows.append((modkey, rr, nm, nm_ru, u.get('Tag', ''), race, cls, cr, u.get('Conversation', ''), where,
                     oneline(m.L(u.get('Description'))[0])[:300], oneline(m.L(u.get('Description'))[1])[:300]))
    return out


def dump_areas(m, ref, rows, modkey):
    tagloc = {}
    for ar, (are, git) in m.areas.items():
        for w in git.get('WaypointList', []):
            tagloc.setdefault((w.get('Tag') or '').lower(), ar)
        for w in git.get('Door List', []):
            tagloc.setdefault((w.get('Tag') or '').lower(), ar)
    areaname = {ar: RL(m, are.get('Name')) for ar, (are, git) in m.areas.items()}
    out = []
    for ar, (are, git) in m.areas.items():
        en, ru, sref = m.L(are.get('Name'))
        trans = []
        for kind, lst in (('дверь', git.get('Door List', [])), ('переход', git.get('TriggerList', []))):
            for x in lst:
                lt = (x.get('LinkedTo') or '').lower()
                if not lt:
                    continue
                dst = tagloc.get(lt)
                trans.append('%s → %s' % (kind, ('%s (%s)' % (areaname.get(dst, dst), dst)) if dst
                                         else ('вне модуля / по скрипту: ' + lt)))
        trans = sorted(set(trans))
        ncre = len(git.get('Creature List', []))
        nplc = len(git.get('Placeable List', []))
        ls = ref.name('loadscreens', are.get('LoadScreenID', 0), 'StrRef', 'Label') if are.get('LoadScreenID') else ''
        out.append('### %s — %s%s' % (ar, clean(en), (' | RU: ' + ru) if ru else ''))
        out.append('Тег `%s`; существ %d, объектов %d; экран загрузки: %s' % (are.get('Tag'), ncre, nplc, ls or '—'))
        if trans:
            out.append('Переходы: ' + '; '.join(trans))
        out.append('')
        rows.append((modkey, ar, clean(en), ru, are.get('Tag'), ncre, nplc, '; '.join(trans)))
    return out


def dump_texts(m, ref, books):
    out = ['## Модуль', '']
    out.append('Название: %s' % m.L(m.ifo.get('Mod_Name'))[0])
    out.append('Стартовый ролик: %s' % (m.ifo.get('Mod_StartMovie') or '—'))
    out.append('Описание модуля: %s\n' % oneline(m.L(m.ifo.get('Mod_Description'))[0]))
    out.append('## Книги и записки (предметы)\n')
    for rr, nm, d, nm_ru, d_ru in books:
        out.append('### %s — %s%s\n' % (rr, nm, (' / ' + nm_ru) if nm_ru else ''))
        if d_ru:
            out.append('RU: ' + clean(d_ru) + '\n')
        out.append('EN: ' + clean(d) + '\n')
    out.append('## Надписи и описания объектов (таблички, надгробия, книжные полки…)\n')
    seen = set()
    for ar, (are, git) in m.areas.items():
        an = RL(m, are.get('Name'))
        for p in git.get('Placeable List', []):
            dl = p.get('Description')
            if isinstance(dl, LocString) and dl.strref in PALETTE_DESC and not dl.subs.get(0):
                continue  # типовое описание из палитры (сундук, шкаф…)
            d = clean(m.L(dl)[0])
            nm = clean(m.L(p.get('LocName'))[0])
            if len(d) < 40 or (nm, d) in seen:
                continue
            seen.add((nm, d))
            d_ru = clean(m.L(dl)[1])
            nm_ru = clean(m.L(p.get('LocName'))[1])
            out.append('- **%s**%s (%s, %s): %s%s' % (nm, (' / ' + nm_ru) if nm_ru else '', an, p.get('Tag'),
                                                    ('RU: ' + d_ru.replace('\n', ' / ') + ' — EN: ') if d_ru else '',
                                                    d.replace('\n', ' / ')))
    # строки из скриптов: литералы и GetStringByStrRef
    out.append('\n## Строки из скриптов (вывод на экран, концовки, речь)\n')
    seen = set()
    for rr in m.erf.of_type('nss'):
        if rr.startswith('achievement'):
            continue  # служебные скрипты EE (достижения)
        s = m.scr.src(rr) or ''
        found = []
        for mm in re.finditer(r'GetStringByStrRef\s*\(\s*(\d+)', s):
            t = m.tlk.get(int(mm.group(1)))
            if t and len(t) > 25:
                found.append('#%s «%s»' % (mm.group(1), oneline(t)))
        for mm in re.finditer(r'"((?:[^"\\\n]|\\.)*)"', s):
            lit = mm.group(1)
            if len(lit) >= 50 and lit.count(' ') >= 6 and not re.search(r'[;{}]|\(\)', lit):
                found.append('«%s»' % oneline(lit))
        for f in found:
            if f in seen:
                continue
            seen.add(f)
            out.append('- `%s`: %s' % (rr, f))
    return out


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(str(x) for x in lines) + '\n')


def tsv(path, header, rows):
    def c(v):
        return '' if v is None else str(v).replace('\t', ' ').replace('\n', ' / ')
    write(path, ['\t'.join(header)] + ['\t'.join(c(v) for v in r) for r in rows])


def icon_index(game):
    """Где лежат иконки (i*) — формат и контейнер."""
    idx = defaultdict(set)
    for k in game.keys:
        for (rr, t), (bi, ri) in k.res.items():
            if rr.startswith('i') and t in (3, 6, 2033):
                idx[rr].add('%s: %s' % (ext(t).upper(), os.path.basename(k.bifs[bi])))
    tp = os.path.join(game.root, 'data', 'txpk')
    if os.path.isdir(tp):
        for fn in os.listdir(tp):
            if fn.lower().endswith('.erf'):
                e = Erf(os.path.join(tp, fn))
                for rr, t in e.order:
                    if rr.startswith('i') and t in (3, 6, 2033):
                        idx[rr].add('%s: txpk/%s' % (ext(t).upper(), fn))
    for (rr, t), p in game.ovr.items():
        if rr.startswith('i') and t in (3, 6, 2033):
            idx[rr].add('%s: ovr' % ext(t).upper())
    return {k: ' + '.join(sorted(v)) for k, v in idx.items()}


def main():
    root, outdir = sys.argv[1], sys.argv[2]
    ru = None
    if '--ru' in sys.argv:
        patch = sys.argv[sys.argv.index('--ru-patch') + 1] if '--ru-patch' in sys.argv else None
        ru = open_tlk(sys.argv[sys.argv.index('--ru') + 1], patch)
    only = None
    if '--only' in sys.argv:
        only = sys.argv[sys.argv.index('--only') + 1].split(',')
    game = Game(root)
    tlk = Tlk(os.path.join(root, 'lang', 'en', 'data', 'dialog.tlk'))
    # описания объектов стандартной палитры — их в «тексты» не берём
    for k in game.keys:
        for (rr, t) in list(k.res):
            if t == EXT2TYPE['utp']:
                try:
                    u = Gff(k.get(rr, t)).root
                    dsc = u.get('Description')
                    if isinstance(dsc, LocString) and dsc.strref is not None:
                        PALETTE_DESC.add(dsc.strref)
                except Exception:
                    pass
    ref = Ref(game, tlk)
    icons = icon_index(game)
    all_lines, all_items, all_cre, all_areas = [], [], [], []
    summary = []
    for ck, (cname, mods) in CAMPAIGNS.items():
        for folder, mname in mods:
            if only and mname not in only:
                continue
            path = os.path.join(root, 'data', 'nwm', mname + '.nwm')
            m = Module(game, path, tlk, ru, ref)
            key = '%s/%s' % (ck, folder)
            base = os.path.join(outdir, 'Кампания_%s' % ck, folder)
            hdr = '# %s — %s (модуль `%s`)\n' % (cname, folder.replace('_', ' '), mname)
            cre, places = creatures_index(m)
            dl, st = dump_dialogs(m, cre, places, all_lines, key)
            write(os.path.join(base, 'диалоги.md'), [hdr, 'Диалогов: %d; реплик NPC: %d; реплик игрока: %d '
                                                         '(варианты «низкий Инт» пропущены: %d).\n'
                                                         'Формат: **Говорящий** [E#] — реплика NPC, _Игрок_ [R#] — ответ; '
                                                         '`#N` — номер строки dialog.tlk; ↪ — переход к уже показанной реплике.\n'
                                                         % (st['dlg'], st['npc'], st['pc'], st['lowint'])] + dl)
            jr, nj = dump_journal(m)
            write(os.path.join(base, 'журнал.md'), [hdr] + jr)
            it, books = dump_items(m, ref, icons, all_items, key)
            write(os.path.join(base, 'предметы.md'), [hdr] + it)
            cr = dump_creatures(m, ref, cre, places, all_cre, key)
            write(os.path.join(base, 'существа.md'), [hdr] + cr)
            ar = dump_areas(m, ref, all_areas, key)
            write(os.path.join(base, 'области.md'), [hdr] + ar)
            tx = dump_texts(m, ref, books)
            write(os.path.join(base, 'тексты.md'), [hdr] + tx)
            summary.append((key, mname, st['dlg'], st['npc'] + st['pc'], nj, len(m.erf.of_type('uti')), len(cre),
                            len(m.areas), len(books)))
            print(key, summary[-1][2:], flush=True)
    tsv(os.path.join(outdir, 'Сводные', 'dialog_tlk_en.tsv'), ['strref', 'EN'] + (['RU'] if ru else []),
        [(i, oneline(tlk.get(i))) + ((oneline(ru.get(i)),) if ru else ()) for i in range(len(tlk)) if tlk.get(i)])
    tsv(os.path.join(outdir, 'Сводные', 'диалоги_строки.tsv'),
        ['модуль', 'диалог', 'узел', 'говорит', 'strref', 'EN', 'RU'], all_lines)
    tsv(os.path.join(outdir, 'Сводные', 'предметы.tsv'),
        ['модуль', 'resref', 'EN', 'RU', 'тип', 'цена', 'сюжет', 'свойства', 'иконка', 'где_иконка', 'описание', 'описание_RU'], all_items)
    tsv(os.path.join(outdir, 'Сводные', 'существа.tsv'),
        ['модуль', 'resref', 'EN', 'RU', 'тег', 'раса', 'классы', 'CR', 'диалог', 'где', 'описание', 'описание_RU'], all_cre)
    tsv(os.path.join(outdir, 'Сводные', 'области.tsv'),
        ['модуль', 'resref', 'EN', 'RU', 'тег', 'существ', 'объектов', 'переходы'], all_areas)
    with open(os.path.join(outdir, 'Сводные', 'сводка.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
