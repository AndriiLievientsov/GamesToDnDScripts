"""Проверка метаданных брю Homebrewery (блок ```metadata``` — это YAML).

    python -m advkit.check.brew_meta файл_Homebrewery.txt [...]

Ловит то, из-за чего NEW → FROM UPLOAD молча не открывает файл: двоеточие
в значении без кавычек, табы, пустой title. С --fix берёт проблемные значения в кавычки.
"""
import re, sys

def parse(text):
    m = re.match(r'```metadata\n(.*?)\n```', text, re.S)
    return (m.group(1), m.start(1), m.end(1)) if m else (None, 0, 0)

def check(path, fix=False):
    s = open(path, encoding='utf-8').read()
    meta, a, b = parse(s)
    if meta is None:
        return ['нет блока ```metadata``` (для FROM UPLOAD он нужен; файл «для вставки» — без него)']
    errs, out = [], []
    for i, line in enumerate(meta.split('\n'), 1):
        if '\t' in line:
            errs.append(f'строка {i}: таб')
        k, _, v = line.partition(':')
        v = v.strip()
        if v and not (v[0] in '"\'' ) and (': ' in v or v.startswith(('{', '[', '&', '*', '!', '|', '>', '%', '@'))):
            errs.append(f'строка {i} ({k}): значение нужно взять в кавычки')
            if fix:
                line = f'{k}: "' + v.replace('"', '\\"') + '"'
        out.append(line)
    try:
        import yaml
        d = yaml.safe_load('\n'.join(out))
        if not d.get('title'):
            errs.append('пустой title')
    except ImportError:
        pass
    except Exception as e:
        errs.append(f'YAML: {e}')
    if fix and errs:
        open(path, 'w', encoding='utf-8').write(s[:a] + '\n'.join(out) + s[b:])
    return errs

if __name__ == '__main__':
    fix = '--fix' in sys.argv
    bad = 0
    for p in [x for x in sys.argv[1:] if x != '--fix']:
        e = check(p, fix)
        print(('OK  ' if not e else 'ERR ') + p)
        for x in e: print('    ' + x)
        bad += bool(e)
    sys.exit(1 if bad and not fix else 0)
