# -*- coding: utf-8 -*-
"""
extras_nwn1.py — дополнения к выгрузке: концовки, экраны глав и загрузок, премиум-модули, иконки.
Запуск: python3 extras_nwn1.py <папка игры> <папка вывода _данные_игры_NWN1> [--ru <tlk|txt>] [--ru-patch <csv>]
Запускать после extract_nwn1.py (берёт куски из готовых диалоги.md).
"""
import os
import re
import sys
import json
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # для запуска отдельным скриптом
try:  # пакетом: python -m advkit.extract.aurora.extras_nwn1
    from .aurora import Game, Erf, Gff, Tlk, LocString, ext, EXT2TYPE, open_tlk
except ImportError:  # отдельным скриптом рядом с aurora.py
    from aurora import Game, Erf, Gff, Tlk, LocString, ext, EXT2TYPE, open_tlk  # noqa
try:
    from .extract_nwn1 import CAMPAIGNS, icon_index, write
except ImportError:
    from extract_nwn1 import CAMPAIGNS, icon_index, write  # noqa

ENDINGS = [
    ('OC', '06_Глава_4', ['m4q01b25arib', 'm4q01b26maug', 'm4_finalhaedra', 'm4q01a04nash']),
    ('SoU', '03_Глава_2', ['heurodis', 'heurodis2', 'heurodistaunts']),
    ('HotU', '03_Глава_3', ['h9_mephistophele', 'h10_narrator']),
]


def section(text, name):
    i = text.find('### %s ' % name)
    if i < 0:
        return None
    j = text.find('\n### ', i + 5)
    k = text.find('\n## ', i + 5)
    ends = [x for x in (j, k) if x > 0]
    return text[i:min(ends) if ends else len(text)].rstrip()


def main():
    root, out = sys.argv[1], sys.argv[2]
    game = Game(root)
    tlk = Tlk(os.path.join(root, 'lang', 'en', 'data', 'dialog.tlk'))
    ru = None
    if '--ru' in sys.argv:
        patch = sys.argv[sys.argv.index('--ru-patch') + 1] if '--ru-patch' in sys.argv else None
        ru = open_tlk(sys.argv[sys.argv.index('--ru') + 1], patch)

    # 1. Концовки
    lines = ['# Концовки и финальные сцены (выдержки из диалоги.md)', '',
             'Финал каждой кампании — диалоги с условиями по флагам. Ролики концовок (ending.wbm, xp1_closing.wbm) '
             'текста в файлах не имеют — озвучка и картинка.', '']
    for ck, folder, names in ENDINGS:
        p = os.path.join(out, 'Кампания_%s' % ck, folder, 'диалоги.md')
        t = open(p, encoding='utf-8').read()
        lines.append('## %s — %s\n' % (CAMPAIGNS[ck][0], folder.replace('_', ' ')))
        for n in names:
            s = section(t, n)
            if s:
                lines += ['#' + s, '']
    write(os.path.join(out, 'Тексты_общие', 'концовки.md'), lines)

    # 2. Экраны глав и загрузок
    lines = ['# Экраны глав и загрузок', '',
             'Межглавные экраны — ролики WBM (data/mov). Их текст — озвучка, в dialog.tlk его нет; '
             'для книги понадобится расшифровка по видео или по прохождению.', '',
             '| Кампания | Модуль | Название | Стартовый ролик |', '|---|---|---|---|']
    for ck, (cname, mods) in CAMPAIGNS.items():
        for folder, mname in mods:
            e = Erf(os.path.join(root, 'data', 'nwm', mname + '.nwm'))
            ifo = Gff(e.get('module', 'ifo')).root
            nm = ifo.get('Mod_Name')
            lines.append('| %s | %s | %s | %s |' % (ck, mname, nm.text(tlk) if nm else '', ifo.get('Mod_StartMovie') or '—'))
    mov = sorted(os.listdir(os.path.join(root, 'data', 'mov')))
    lines += ['', 'Ролики в data/mov: ' + ', '.join(mov), '']
    ls = game.twoda('loadscreens')
    lines.append('## Экраны загрузки (loadscreens.2da): %d строк' % len(ls.rows))
    lines.append('Картинки загрузки — текстуры (BMResRef); подписей у них нет.\n')
    lh = game.twoda('loadhints')
    if lh:
        lines.append('## Подсказки на экране загрузки (loadhints.2da)\n')
        for r, row in sorted(lh.rows.items()):
            v = row.get('HINT') or row.get('Hint') or next((x for x in row.values() if x and x.isdigit()), None)
            if v and v.isdigit():
                s = tlk.get(int(v))
                if s:
                    r = ru.get(int(v)) if ru else ''
                    lines.append('- %s%s `#%s`' % (('RU: ' + r.replace('\n', ' ') + ' — EN: ') if r else '',
                                                  s.replace('\n', ' '), v))
    write(os.path.join(out, 'Тексты_общие', 'экраны_глав_и_загрузок.md'), lines)

    # 3. Премиум-модули и прочие модули установки
    camp = {m for _, (_, mods) in CAMPAIGNS.items() for _, m in mods}
    repo = {}
    for sub in ('nwm', 'mod'):
        rp = os.path.join(root, 'data', sub, 'repository.json')
        if os.path.exists(rp):
            j = json.load(open(rp, encoding='utf-8'))
            for c in j.get('campaigns', []):
                for mm in c.get('modules', []) or []:
                    fn = mm if isinstance(mm, str) else (mm.get('filename') or mm.get('file') or '')
                    repo[os.path.splitext(fn)[0].lower()] = c
                repo[c.get('name', '').lower()] = c
    lines = ['# Модули установки помимо трёх кампаний', '',
             '| Файл | Название (ifo) | Областей | Диалогов | Предметов | Языки встроенных строк | Свой TLK | Хаки |',
             '|---|---|---|---|---|---|---|---|']
    descs = []
    for sub in ('nwm', 'mod'):
        d = os.path.join(root, 'data', sub)
        for fn in sorted(os.listdir(d)):
            b, x = os.path.splitext(fn)
            if x.lower() not in ('.nwm', '.mod') or b in camp:
                continue
            try:
                e = Erf(os.path.join(d, fn))
                ifo = Gff(e.get('module', 'ifo')).root
            except Exception as ex:
                lines.append('| %s | ошибка: %s |' % (fn, ex))
                continue
            langs = Counter()
            uses_tlk = 0
            for rr in e.of_type('dlg')[:40]:
                g = Gff(e.get(rr, 'dlg')).root
                for en in g.get('EntryList', [])[:30]:
                    ls_ = en.get('Text')
                    if isinstance(ls_, LocString):
                        for k in ls_.subs:
                            langs[k] += 1
                        if ls_.strref is not None and not ls_.subs:
                            uses_tlk += 1
            lang = ', '.join('%s:%d' % ({0: 'en', 1: 'fr', 2: 'de', 3: 'it', 4: 'es', 5: 'pl'}.get(k, k), v)
                             for k, v in langs.most_common())
            if uses_tlk:
                lang += '; строк из dialog.tlk: %d' % uses_tlk
            haks = [h.get('Mod_Hak') for h in ifo.get('Mod_HakList', [])] or ([ifo.get('Mod_Hak')] if ifo.get('Mod_Hak') else [])
            nm = ifo.get('Mod_Name')
            nm = nm.text(tlk) if isinstance(nm, LocString) else nm
            lines.append('| %s/%s | %s | %d | %d | %d | %s | %s | %s |' % (
                sub, fn, nm, len(ifo.get('Mod_Area_list', [])), len(e.of_type('dlg')), len(e.of_type('uti')),
                lang, ifo.get('Mod_CustomTlk') or '—', ', '.join(haks) or '—'))
            dsc = ifo.get('Mod_Description')
            dsc = dsc.text(tlk) if isinstance(dsc, LocString) else ''
            descs.append('### %s\n%s\n' % (fn, (dsc or '').strip()[:1500]))
    lines += ['', '## Описания из module.ifo', ''] + descs
    if repo:
        lines += ['', '## Кампании из repository.json (лаунчер EE)', '']
        seen = set()
        for c in repo.values():
            if id(c) in seen:
                continue
            seen.add(id(c))
            lines.append('- **%s** — %s' % (c.get('name'), re.sub(r'\s+', ' ', c.get('description', ''))[:400]))
    write(os.path.join(out, 'Модули_установки.md'), lines)

    # 4. Иконки предметов: где и в каком формате
    icons = icon_index(game)
    fmt = Counter()
    for v in icons.values():
        for part in v.split(' + '):
            fmt[part.split(':')[0] + ' — ' + part.split(':', 1)[1].strip()] += 1
    lines = ['# Иконки предметов: где лежат и в каком формате', '',
             'Иконки пока не вынимались — только учёт. Имена иконок по baseitems.2da: простые и слоёные '
             '`i<ItemClass>_<NNN>` (ModelPart1), оружие и составные — три части `_b_/_m_/_t_` '
             '(низ, середина, верх, склеиваются по альфе), броня — из частей тела (ip*). '
             'Слоёные (PLT) раскрашиваются палитрой при выводе.', '',
             '| Формат — контейнер | Иконок i* |', '|---|---|']
    for k, v in fmt.most_common():
        lines.append('| %s | %d |' % (k, v))
    lines += ['', 'У большинства иконок есть две копии: TGA (классическая, в textures_*.bif / xp*_textures.bif) '
              'и DDS (EE, txpk_misc.bif и data/txpk/*.erf). Для книги достаточно TGA; DDS — запасной вариант. '
              'Иконки предметов конкретной главы — колонка «Иконка» в предметы.md и Сводные/предметы.tsv.']
    write(os.path.join(out, 'Иконки_где_лежат.md'), lines)
    print('ok')


if __name__ == '__main__':
    main()
