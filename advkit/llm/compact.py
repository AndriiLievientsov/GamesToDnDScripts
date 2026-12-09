"""Сжать выгрузку перед отправкой модели: только русский текст (или английский, если русского нет),
без номеров строк TLK, условий и действий скриптов, без переходов «↪». Дерево реплик сохраняется
отступами. Понимает формат диалогов и журнала advkit/extract/aurora; прочий markdown идёт как есть.
"""
import re

_LINE = re.compile(r'^(\s*)- (.*)$')
_SPK = re.compile(r'^\*\*(.+?)\*\* \[E\d+\]: (.*)$')
_PC = re.compile(r'^_Игрок_ \[R\d+\]: (.*)$')
_EN_RU = re.compile(r'^«(.*?)» \| RU: «(.*?)»(.*)$')
_EN = re.compile(r'^«(.*?)»(.*)$')
_JRN = re.compile(r'журнал: ([^)]+?)\)')
_CMT = re.compile(r'комм\.: ([^)]+?)\)')
_STR = re.compile(r'`#\d+`')


def _text(rest):
    """«EN» | RU: «RU» хвост → (текст, хвост)."""
    m = _EN_RU.match(rest)
    if m:
        return (m.group(2) or m.group(1)), m.group(3)
    m = _EN.match(rest)
    if m:
        return m.group(1), m.group(2)
    return rest, ''


def _tail(tail, keep_comments):
    marks = [f'[журнал {j.strip()}]' for j in _JRN.findall(tail)]
    if keep_comments:
        marks += [f'(прим.: {c.strip()})' for c in _CMT.findall(tail)]
    return (' ' + ' '.join(marks)) if marks else ''


def dialogs(md, keep_comments=True):
    out = []
    for raw in md.splitlines():
        s = raw.rstrip()
        if not s:
            continue
        if s.startswith('# ') or s.startswith('Диалогов:') or s.startswith('Формат:'):
            continue
        if s.startswith('## '):
            out.append('\n' + s); continue
        if s.startswith('### '):
            h = s[4:]
            tag, _, name = h.partition(' — ')
            name = '' if name.startswith('владелец не найден') else name
            out.append(f'### {name} ({tag})' if name else f'### {tag}'); continue
        if s.startswith('**Начало'):
            out.append(re.sub(r'\*\*(Начало \d+)\*\*.*', r'\1:', s)); continue
        m = _LINE.match(s)
        if not m:
            out.append(_STR.sub('', s)); continue
        ind, body = len(m.group(1)) // 2, m.group(2)
        if body.startswith('↪'):
            continue
        m2 = _SPK.match(body)
        if m2:
            txt, tail = _text(m2.group(2))
            out.append('  ' * ind + f'{m2.group(1)}: {txt}{_tail(tail, keep_comments)}'); continue
        m3 = _PC.match(body)
        if m3:
            if m3.group(1).startswith('[продолжить]'):
                t = _tail(m3.group(1), False)
                if t:
                    out.append('  ' * ind + f'> Игрок:{t}')
                continue
            txt, tail = _text(m3.group(1))
            out.append('  ' * ind + f'> Игрок: {txt}{_tail(tail, False)}'); continue
        out.append('  ' * ind + _STR.sub('', body))
    return '\n'.join(out).strip() + '\n'


def journal(md):
    out = []
    for raw in md.splitlines():
        s = raw.rstrip()
        if not s or s.startswith('# '):
            continue
        if s.startswith('### '):
            h = s[4:]
            en, _, ru = h.partition('RU:')
            en = re.sub(r'\s*\(тег `[^`]*`\)', '', en).strip()
            out.append(f'\n### {ru.strip() or en}'); continue
        m = re.match(r'^- \*\*(\d+)\*\*: (.*)$', s)
        if m:
            txt, _ = _text(m.group(2))
            out.append(f'- {m.group(1)}: {txt}'); continue
        if s.startswith('приоритет'):
            continue
        out.append(_STR.sub('', s))
    return '\n'.join(out).strip() + '\n'


def split_units(text):
    """Разбить сжатые диалоги на единицы (диалог «### …») с привязкой к области «## …»."""
    units, area, cur = [], '', []

    def flush():
        if cur:
            units.append((area, '\n'.join(cur)))
    for line in text.splitlines():
        if line.startswith('## '):
            flush(); cur = []; area = line[3:].strip(); continue
        if line.startswith('### '):
            flush(); cur = [line]; continue
        if line.strip():
            cur.append(line)
    flush()
    return units
