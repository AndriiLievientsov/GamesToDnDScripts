"""Диалоги BG3 (.lsj) -> md (RU + EN, кто говорит, условия, ветки) и tsv по актам.
python dialogs.py [фильтр_пути]
"""
import os, sys, json, glob, pickle, re, collections
sys.path.insert(0, os.path.dirname(__file__))
from loca import read_loca
U = os.path.expanduser('~/mnt/Claude/BG3_распаковка')
OUT = os.path.expanduser('~/mnt/TTRPG novelization/01 Балдур Адаптация/_данные_игры_BG3/Диалоги')
ru = read_loca(U+'/loc/Localization/Russian/russian.loca'); en = read_loca(U+'/loc/Localization/English/english.loca')
names = pickle.load(open(U+'/names.pkl', 'rb')); M = pickle.load(open(U+'/maps.pkl', 'rb'))
ABIL = dict(Strength='Сила', Dexterity='Ловкость', Constitution='Телосложение', Intelligence='Интеллект', Wisdom='Мудрость', Charisma='Харизма')
SKILL = dict(Acrobatics='Акробатика', AnimalHandling='Уход за животными', Arcana='Магия', Athletics='Атлетика', Deception='Обман', History='История',
  Insight='Проницательность', Intimidation='Запугивание', Investigation='Анализ', Medicine='Медицина', Nature='Природа', Perception='Внимательность',
  Performance='Выступление', Persuasion='Убеждение', Religion='Религия', SleightOfHand='Ловкость рук', Stealth='Скрытность', Survival='Выживание')
GROUPS = {'GROUP_Daisy': ('Страж сновидений', 'Dream Guardian'), 'GROUP_Players': ('Игрок', 'Player'),
  'GROUP_Daisy_Female': ('Страж сновидений', 'Dream Guardian'), 'GROUP_Daisy_Male': ('Страж сновидений', 'Dream Guardian'), 'GROUP_Companions': ('Спутник', 'Companion'), 'GROUP_GLO_Myrkul': ('Миркул', 'Myrkul')}
def V(n, k, d=None):
    x = n.get(k); return x['value'] if isinstance(x, dict) and 'value' in x else d
def spk_name(uid):
    out = []
    for u in uid.split(';'):
        u = u.strip()
        if not u: continue
        o = names.get(u)
        if o and (o['ru'] or o['en']): out.append((o['ru'] or o['en'], o['en'] or o['name']))
        elif u in M.get('groups', {}):
            gn, ov = M['groups'][u]; o2 = names.get(ov)
            if o2 and o2['ru']: out.append((o2['ru'], o2['en']))
            else: out.append(GROUPS.get(gn, (gn.replace('GROUP_',''), gn.replace('GROUP_',''))))
        elif u in M['tags']: out.append((M['tags'][u], M['tags'][u]))
        elif o: out.append((o['name'], o['name']))
        else: out.append((u[:8], u[:8]))
    if not out: return ('?', '?')
    return (' / '.join(x[0] for x in out[:3]), ' / '.join(x[1] for x in out[:3]))
def flags(n, key):
    res = []
    for fg in (n.get(key) or [{}])[0].get('flaggroup', []) if n.get(key) else []:
        for f in fg.get('flag', []):
            u = V(f, 'UUID'); nm = M['flags'].get(u) or M['tags'].get(u) or u[:8]
            nm = re.sub(r'^[0-9a-f-]{36}_', '', nm)
            res.append(nm + ('' if V(f, 'value', True) else '=0'))
    return res
def texts(n):
    r, e = [], []
    for tt in (n.get('TaggedTexts') or [{}])[0].get('TaggedText', []) if n.get('TaggedTexts') else []:
        for tx in tt.get('TagTexts', [{}])[0].get('TagText', []) if tt.get('TagTexts') else []:
            h = tx.get('TagText', {}).get('handle', '')
            if h: r.append(ru.get(h, '')); e.append(en.get(h, ''))
    return r, e
def dump(f):
    D = json.load(open(f, encoding='utf-8-sig'))['save']['regions']
    d = D['dialog']; ed = D.get('editorData', {})
    syn = (ed.get('synopsis') or {}).get('value', ''); how = (ed.get('HowToTrigger') or {}).get('value', '')
    spk = {}
    for s in (d.get('speakerlist') or [{}])[0].get('speaker', []) if d.get('speakerlist') else []:
        spk[int(V(s, 'index', '0'))] = spk_name(V(s, 'list', ''))
    nodes = {V(n, 'UUID'): n for n in (d['nodes'][0].get('node', []) if d.get('nodes') else [])}
    ids = {}
    for u, n in nodes.items():
        ide = dict((x['key']['value'], x['val']['value']) for x in (n.get('editorData') or [{}])[0].get('data', [])) if n.get('editorData') and n['editorData'][0] else {}
        ids[u] = ide.get('ID', '?')
        n['_ctx'] = ide.get('NodeContext', '') or ide.get('CinematicNodeContext', '')
    roots = [V(x, 'UUID') for x in (d['nodes'][0].get('RootNodes') or []) if V(x,'RootNodes')] or [u for u, n in nodes.items() if V(n, 'Root')]
    roots = [V(x, 'RootNodes') for x in (d['nodes'][0].get('RootNodes') or [])] or roots
    lines, rows, seen = [], [], set()
    def line(u, dep):
        n = nodes.get(u)
        if not n: return
        if u in seen:
            lines.append('  ' * dep + '- ↺ %s' % ids[u]); return
        seen.add(u)
        c = V(n, 'constructor', ''); s = V(n, 'speaker', -1); r, e = texts(n)
        who = spk.get(s, ('Рассказчик', 'Narrator') if s == -666 else ('?', '?'))
        if c == 'TagQuestion': who = ('▸ Игрок', '▸ Player')
        cf, sf = flags(n, 'checkflags'), flags(n, 'setflags')
        extra = ''
        if c in ('ActiveRoll', 'PassiveRoll'):
            dcv = M['dc'].get(V(n, 'DifficultyClassID'), ('?', ''))
            sk = V(n, 'Skill', ''); ab = V(n, 'Ability', '')
            extra = '[%s: %s%s, Сл %s]' % ('Бросок' if c == 'ActiveRoll' else 'Пассивно', ABIL.get(ab, ab), ' (%s)' % SKILL.get(sk, sk) if sk and sk != 'None' else '', dcv[0])
        elif c == 'RollResult': extra = '[%s]' % ('успех' if V(n, 'Success') else 'провал')
        elif c == 'Jump': extra = '→ %s' % ids.get(V(n, 'jumptarget'), '?')
        elif c == 'Alias': extra = '= %s' % ids.get(V(n, 'SourceNode'), '?')
        elif c == 'Nested Dialog': extra = '[вложенный диалог]'
        elif c == 'Trade': extra = '[торговля]'
        cond = (' {если: %s}' % ', '.join(cf)) if cf else ''
        st = (' {ставит: %s}' % ', '.join(sf)) if sf else ''
        if r:
            t_ru = ' ‖ '.join(x for x in r if x).replace('\n', ' / ') or '…'; t_en = ' ‖ '.join(x for x in e if x).replace('\n', ' / ')
            lines.append('  ' * dep + '- %s **%s**: %s %s%s%s' % (ids[u], who[0], t_ru, extra, cond, st))
            if t_en: lines.append('  ' * dep + '  _EN %s: %s_' % (who[1], t_en))
            rows.append((os.path.basename(f), ids[u], who[0], who[1], t_ru.replace('\t',' ').replace('\n',' / '), t_en.replace('\t',' ').replace('\n',' / '), ';'.join(cf), ';'.join(sf), extra))
        else:
            ctx = (' (%s)' % n['_ctx'][:120]) if n['_ctx'] and c == 'TagCinematic' else ''
            lines.append('  ' * dep + '- %s _%s_ %s%s%s%s' % (ids[u], c, extra, ctx, cond, st))
        for ch in (n.get('children') or [{}])[0].get('child', []) if n.get('children') else []:
            line(V(ch, 'UUID'), dep + 1)
    for r_ in roots: line(r_, 0)
    for u in nodes:
        if u not in seen: line(u, 0)
    hdr = ['## %s' % os.path.basename(f)[:-4]]
    if syn: hdr.append('_Синопсис (редактор): %s_' % syn.replace('\n', ' '))
    if how: hdr.append('_Запуск: %s_' % how.replace('\n', ' '))
    if spk: hdr.append('Говорят: ' + '; '.join('%d — %s (%s)' % (k, v[0], v[1]) for k, v in sorted(spk.items())))
    return hdr + [''] + lines + [''], rows
def main(flt=''):
    fs = sorted(glob.glob(U+'/gustav/Mods/*/Story/Dialogs/**/*.lsj', recursive=True))
    groups = collections.defaultdict(list)
    for f in fs:
        if flt.startswith('!'):
            if any(x in f for x in flt[1:].split(',')): continue
        elif flt and flt not in f: continue
        rel = f.split('/Story/Dialogs/')[1]; parts = rel.split('/')
        key = '/'.join(parts[:3]) if len(parts) > 3 else '/'.join(parts[:-1]) if len(parts) > 1 else '_корень'
        key = re.sub(r'/(ADs|VBs|PADs|Ambient)$', r'_\1', key)
        groups[key].append(f)
    os.makedirs(OUT, exist_ok=True)
    tsv = collections.defaultdict(list); stat = []
    for key, lst in sorted(groups.items()):
        md = ['# Диалоги: %s' % key, '', 'Файлов: %d. Строка: ID узла, **кто говорит**, текст RU; ниже _EN_. ▸ — реплика игрока. {если: …} — проверяемые флаги, {ставит: …} — выставляемые. [Бросок …, Сл N] — проверка. → N — переход, ↺ — повтор узла.' % len(lst), '']
        n_lines = 0
        for f in lst:
            try: h, rows = dump(f)
            except Exception as ex: h, rows = ['## %s — ошибка %s' % (os.path.basename(f), ex)], []
            if not rows: continue
            md += h; n_lines += len(rows)
            act = key.split('/')[0]; tsv[act] += rows
        if n_lines:
            p = os.path.join(OUT, key.replace('/', '__') + '.md')
            open(p, 'w', encoding='utf-8').write('\n'.join(md)); stat.append((key, len(lst), n_lines))
    for act, rows in tsv.items():
        with open(os.path.join(OUT, '_' + act + '.tsv'), 'w', encoding='utf-8') as g:
            g.write('файл\tузел\tкто_RU\tкто_EN\tRU\tEN\tусловия\tставит\tпроверка\n')
            for r in rows: g.write('\t'.join(r) + '\n')
    import pickle as _p
    IP = U + '/dialog_index.pkl'; idx = _p.load(open(IP,'rb')) if os.path.exists(IP) else {}
    for k, a, b in stat: idx[k] = (a, b)
    _p.dump(idx, open(IP,'wb'))
    with open(os.path.join(OUT, '_Указатель.md'), 'w', encoding='utf-8') as g:
        g.write('# Диалоги BG3 — указатель\n\nФайл области: имя с «__» вместо «/». tsv по актам: _Act1.tsv и т. д.\n\n| Область | Файлов | Строк |\n|---|---|---|\n')
        for k, (a, b) in sorted(idx.items()): g.write('| %s | %d | %d |\n' % (k, a, b))
    print('групп', len(stat), 'строк', sum(s[2] for s in stat))
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else '')
