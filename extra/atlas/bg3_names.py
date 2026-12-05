"""Официальные русские названия из Baldur's Gate 3: английская и русская локализации сопоставляются по ключу строки.

    python bg3_names.py "Rosymorn Monastery" "Goblin Camp" ...     — русские варианты для точных английских строк
    python bg3_names.py --grep "Monastery"                          — английские строки (до 60 знаков), содержащие текст

Нужны bg3_pak.py и lz4. Файлы english.loca / russian.loca извлекаются в папку кэша рядом со скриптом.
Формат .loca: 'LOCA', число записей, смещение текстов; записи — ключ 64 байта, версия 2, длина 4; тексты подряд.
"""
import os, sys, struct, re
from collections import Counter
import bg3_pak

GAME = r'F:\SteamLibrary\steamapps\common\Baldurs Gate 3\Data\Localization'
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_bg3_cache')


def loca(path):
    data = open(path, 'rb').read()
    magic, n, off = struct.unpack('<4sII', data[:12])
    assert magic == b'LOCA', magic
    out, pos, t = {}, 12, off
    for _ in range(n):
        key = data[pos:pos + 64].split(b'\0', 1)[0].decode()
        ln = struct.unpack('<I', data[pos + 66:pos + 70])[0]
        out[key] = data[t:t + ln].rstrip(b'\0').decode('utf-8', 'replace')
        pos += 70; t += ln
    return out


def table(lang):
    f = os.path.join(CACHE, f'{lang}.loca')
    if not os.path.isfile(f):
        pak = os.path.join(GAME, 'English.pak' if lang == 'english' else 'Russian', '' if lang == 'english' else 'Russian.pak')
        pak = pak.rstrip('\\/')
        e = next(x for x in bg3_pak.entries(pak) if x[0].endswith(f'/{lang}.loca') and 'Gender' not in x[0])
        bg3_pak.extract(pak, e, f)
    return loca(f)


def main():
    en, ru = table('english'), table('russian')
    clean = lambda s: re.sub(r'<[^>]+>', '', s).strip()
    if sys.argv[1] == '--grep':
        q = sys.argv[2].lower()
        for k, v in en.items():
            v = clean(v)
            if q in v.lower() and len(v) <= 60:
                print(f'{v}  →  {clean(ru.get(k, ""))}')
        return
    for name in sys.argv[1:]:
        c = Counter(clean(ru[k]) for k, v in en.items() if clean(v) == name and k in ru)
        print(f'{name}: ' + ('; '.join(f'{r} ({n})' for r, n in c.most_common(4)) or '—'))


if __name__ == '__main__':
    main()
