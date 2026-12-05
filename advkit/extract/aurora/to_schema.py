# -*- coding: utf-8 -*-
"""
to_schema.py — готовая выгрузка Aurora (extract_nwn1.py) → файлы по docs/SCHEMA.md advkit.
Игру не читает: берёт только «Сводные/*.tsv» и «Сводные/сводка.json» в папке выгрузки.

Запуск:
  python3 -m advkit.extract.aurora.to_schema <папка _данные_игры_X> --game "Neverwinter Nights" \
      --edition "EE 89.8193.37-17 (GOG)" [--ru-source "описание русского текста"] [--langs en,de,...]

Пишет в ту же папку: meta.json, items.tsv, creatures.tsv, areas.tsv, names.tsv, summary.md.
Существующие md не трогает. Печатает сводку и только отклонения.
"""
import argparse
import csv
import datetime
import json
import os
import re
from collections import OrderedDict, Counter

VERSION = 'aurora/to_schema 0.1'


def read_tsv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8', newline='') as f:
        rows = list(csv.reader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
    if not rows:
        return []
    head = rows[0]
    return [dict(zip(head, r + [''] * (len(head) - len(r)))) for r in rows[1:]]


def write_tsv(path, header, rows):
    def c(v):
        return '' if v is None else str(v).replace('\t', ' ').replace('\r', '').replace('\n', ' / ')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(header) + '\n')
        for r in rows:
            f.write('\t'.join(c(r.get(h, '')) for h in header) + '\n')


def merge_by_id(rows, key, fields):
    """Одна строка на id; модули, где встречается, — в where через «; »."""
    out = OrderedDict()
    for r in rows:
        k = r.get(key, '')
        if not k:
            continue
        if k not in out:
            out[k] = {f: r.get(f, '') for f in fields}
            out[k]['_mods'] = [r.get('модуль', '')]
        else:
            o = out[k]
            for f in fields:
                if not o.get(f) and r.get(f):
                    o[f] = r[f]
            if r.get('модуль') not in o['_mods']:
                o['_mods'].append(r.get('модуль', ''))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data')
    ap.add_argument('--game', default='Neverwinter Nights')
    ap.add_argument('--edition', default='')
    ap.add_argument('--ru-source', default='')
    ap.add_argument('--langs', default='')
    a = ap.parse_args()
    S = os.path.join(a.data, 'Сводные')
    warn = []

    items = read_tsv(os.path.join(S, 'предметы.tsv'))
    cre = read_tsv(os.path.join(S, 'существа.tsv'))
    areas = read_tsv(os.path.join(S, 'области.tsv'))
    lines = read_tsv(os.path.join(S, 'диалоги_строки.tsv'))
    names = read_tsv(os.path.join(S, 'имена_RU.tsv'))
    summ = json.load(open(os.path.join(S, 'сводка.json'), encoding='utf-8')) if os.path.exists(
        os.path.join(S, 'сводка.json')) else []

    # items.tsv
    it = merge_by_id(items, 'resref', ['EN', 'RU', 'тип', 'цена', 'описание', 'описание_RU', 'иконка'])
    rows = []
    for k, v in it.items():
        rows.append({'id': k, 'ru': v['RU'], 'en': v['EN'], 'type': v['тип'], 'price': v['цена'],
                     'desc_ru': v['описание_RU'], 'desc_en': v['описание'], 'icon': v['иконка'],
                     'where': '; '.join(v['_mods'])})
    write_tsv(os.path.join(a.data, 'items.tsv'),
              ['id', 'ru', 'en', 'type', 'price', 'desc_ru', 'desc_en', 'icon', 'where'], rows)
    n_items, n_items_noru = len(rows), sum(1 for r in rows if r['en'] and not r['ru'])

    # creatures.tsv
    cr = merge_by_id(cre, 'resref', ['EN', 'RU', 'CR', 'классы', 'раса', 'диалог', 'где'])
    rows = []
    for k, v in cr.items():
        lvl = ('CR ' + v['CR'] if v['CR'] else '') + ((' · ' + v['классы']) if v['классы'] else '')
        where = '; '.join(v['_mods']) + ((' — ' + v['где']) if v['где'] else '')
        rows.append({'id': k, 'ru': v['RU'], 'en': v['EN'], 'level_or_cr': lvl, 'race': v['раса'],
                     'faction': '', 'dialog': v['диалог'], 'where': where})
    write_tsv(os.path.join(a.data, 'creatures.tsv'),
              ['id', 'ru', 'en', 'level_or_cr', 'race', 'faction', 'dialog', 'where'], rows)
    n_cre, n_cre_noru = len(rows), sum(1 for r in rows if r['en'] and not r['ru'])

    # areas.tsv
    rows = []
    for r in areas:
        exits = sorted(set(re.findall(r'\(([a-z0-9_]+)\)', r.get('переходы', ''))))
        ext = [x for x in r.get('переходы', '').split('; ') if 'вне модуля' in x]
        rows.append({'id': r['resref'], 'ru': r['RU'], 'en': r['EN'], 'module/region': r['модуль'],
                     'exits': ';'.join(exits + ['script:' + e.split(': ')[-1] for e in ext]), 'map': ''})
    write_tsv(os.path.join(a.data, 'areas.tsv'), ['id', 'ru', 'en', 'module/region', 'exits', 'map'], rows)
    n_areas, n_areas_noru = len(rows), sum(1 for r in rows if r['en'] and not r['ru'])

    # names.tsv: ключевые имена (с проверкой согласованности) + имена существ и мест из выгрузки
    out = OrderedDict()
    for r in names:
        other = []
        if r.get('ru_exact_variants') and ';' in r['ru_exact_variants']:
            other.append('подписи: ' + r['ru_exact_variants'])
        if r.get('other_variants'):
            other.append('в тексте: ' + r['other_variants'])
        if r.get('glossary'):
            other.append('глоссарий Балдура v3.7: ' + r['glossary'])
        if r.get('flag'):
            other.append('⚑ ' + r['flag'])
        out[r['en']] = {'en': r['en'], 'ru_game': r.get('ru_game', ''),
                        'ru_other': ' | '.join(other), 'kind': 'ключевое (%s)' % (r.get('source') or '—')}
    pairs = Counter()
    for src, kind in ((cre, 'существо'), (areas, 'место')):
        for r in src:
            if r.get('EN') and r.get('RU'):
                pairs[(r['EN'], r['RU'], kind)] += 1
    by_en = OrderedDict()
    for (en, ru, kind), c in pairs.most_common():
        by_en.setdefault((en, kind), []).append((ru, c))
    for (en, kind), vs in by_en.items():
        if en in out:
            continue
        other = '; '.join('%s×%d' % v for v in vs[1:])
        out[en] = {'en': en, 'ru_game': vs[0][0], 'ru_other': ('иные переводы: ' + other) if other else '', 'kind': kind}
    write_tsv(os.path.join(a.data, 'names.tsv'), ['en', 'ru_game', 'ru_other', 'kind'], list(out.values()))
    n_names = len(out)
    n_multi = sum(1 for v in out.values() if v['ru_other'].startswith('иные') or '⚑' in v['ru_other'])

    # meta.json
    mods = [{'key': s[0], 'module': s[1], 'dialogs': s[2], 'lines': s[3], 'journal': s[4], 'items': s[5],
             'creatures': s[6], 'areas': s[7], 'books': s[8]} for s in summ]
    camps = OrderedDict()
    for m in mods:
        camps.setdefault(m['key'].split('/')[0], []).append(m['module'])
    has_ru = any(r.get('RU') for r in lines)
    meta = OrderedDict([
        ('game', a.game), ('edition', a.edition), ('engine', 'Aurora (BioWare)'),
        ('languages', {'game': [x for x in a.langs.split(',') if x], 'ru_in_game': False,
                       'ru_in_export': has_ru, 'ru_source': a.ru_source}),
        ('campaigns', camps), ('modules', mods),
        ('exported', datetime.date.today().isoformat()), ('script', VERSION),
    ])
    with open(os.path.join(a.data, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

    # summary.md
    tl = Counter()
    for m in mods:
        for k in ('dialogs', 'lines', 'journal', 'items', 'creatures', 'areas', 'books'):
            tl[k] += m[k]
    n_lines = sum(1 for r in lines if r.get('EN'))
    n_lines_ru = sum(1 for r in lines if r.get('EN') and r.get('RU'))
    sm = ['# %s — сводка выгрузки' % a.game, '',
          'Издание: %s. Движок: Aurora. Выгрузка: %s, %s.' % (a.edition or '—', meta['exported'], VERSION),
          'Русский текст: %s.' % (a.ru_source or ('есть' if has_ru else 'нет')), '',
          '## Состав', '',
          '| Кампания | Модули |', '|---|---|']
    for c, ms in camps.items():
        sm.append('| %s | %s |' % (c, ', '.join(ms)))
    sm += ['', '## Числа по модулям', '',
           '| Модуль | Диалогов | Реплик | Записей журнала | Предметов | Существ | Областей | Книг |',
           '|---|---|---|---|---|---|---|---|']
    for m in mods:
        sm.append('| %s | %d | %d | %d | %d | %d | %d | %d |' % (m['key'], m['dialogs'], m['lines'], m['journal'],
                                                                 m['items'], m['creatures'], m['areas'], m['books']))
    sm.append('| **Всего** | %d | %d | %d | %d | %d | %d | %d |' % tuple(
        tl[k] for k in ('dialogs', 'lines', 'journal', 'items', 'creatures', 'areas', 'books')))
    sm += ['', '## Файлы по SCHEMA', '',
           '| Файл | Строк | Без RU |', '|---|---|---|',
           '| items.tsv (уникальные шаблоны) | %d | %d |' % (n_items, n_items_noru),
           '| creatures.tsv (уникальные шаблоны) | %d | %d |' % (n_cre, n_cre_noru),
           '| areas.tsv | %d | %d |' % (n_areas, n_areas_noru),
           '| names.tsv | %d | имён с разными переводами или отметкой: %d |' % (n_names, n_multi),
           '| реплики диалогов (Сводные/диалоги_строки.tsv) | %d | %d |' % (n_lines, n_lines - n_lines_ru),
           '', '## Не выгружено / ограничения', '',
           '- Межглавные ролики (WBM): текст озвучен, в TLK его нет.',
           '- Переходы между модулями — скриптом (в areas.tsv как `script:<тег>`).',
           '- Карты областей (map) — в файлах игры нет картинок, колонка пустая.',
           '- journal.md, dialogs/, texts.md по SCHEMA — пока в виде папок модулей (Кампания_*/<глава>/*.md).']
    if n_items_noru or n_cre_noru:
        warn.append('без RU: предметов %d, существ %d (встроенные в модуль строки без TLK)' % (n_items_noru, n_cre_noru))
    with open(os.path.join(a.data, 'summary.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(sm) + '\n')

    print('SCHEMA: items %d, creatures %d, areas %d, names %d (разные переводы: %d); реплик с RU %d/%d'
          % (n_items, n_cre, n_areas, n_names, n_multi, n_lines_ru, n_lines))
    for w in warn:
        print('  ! ' + w)


if __name__ == '__main__':
    main()
