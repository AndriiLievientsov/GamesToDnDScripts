"""Ссылки на картинки в брю: список, замена jsDelivr → raw.githubusercontent, проверка, что файл отдаётся.

    python -m advkit.check.links брю.txt              # сводка: сколько ссылок, на что
    python -m advkit.check.links брю.txt --raw        # заменить jsDelivr на raw (файл правится на месте)
    python -m advkit.check.links брю.txt --http       # HEAD-запрос по каждой ссылке (нужна сеть)
    python -m advkit.check.links брю.txt --local DIR  # есть ли файл в локальной копии репозитория (DIR = корень DnDPicture)

jsDelivr не отдаёт файлы репозиториев больше 50 МБ (403 «Package size exceeded»), поэтому
DnDPicture подключаем через raw.githubusercontent.com.
"""
import re, sys, os, urllib.request
JSD = 'https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/'
RAW = 'https://raw.githubusercontent.com/AndriiLievientsov/DnDPicture/master/'
IMG = re.compile(r'!\[[^\]]*\]\((https?://[^)\s]+)\)')

def main(a):
    path = a[0]; s = open(path, encoding='utf-8').read()
    if '--raw' in a:
        n = s.count(JSD); s = s.replace(JSD, RAW); open(path, 'w', encoding='utf-8').write(s)
        print(f'заменено jsDelivr → raw: {n}')
    urls = IMG.findall(s); uniq = sorted(set(urls))
    print(f'ссылок {len(urls)}, разных {len(uniq)}; jsDelivr {sum(u.startswith(JSD) for u in uniq)}, raw {sum(u.startswith(RAW) for u in uniq)}')
    if '--local' in a:
        root = a[a.index('--local') + 1]
        miss = [u for u in uniq if u.startswith((RAW, JSD)) and not os.path.exists(os.path.join(root, u.replace(RAW, '').replace(JSD, '')))]
        print('нет в локальной копии:', len(miss)); [print('   ', u) for u in miss]
    if '--http' in a:
        bad = []
        for u in uniq:
            try:
                r = urllib.request.urlopen(urllib.request.Request(u, method='HEAD'), timeout=30); code = r.status
            except Exception as e:
                code = getattr(e, 'code', str(e))
            if code != 200: bad.append((code, u))
        print('не отдаются:', len(bad)); [print('   ', c, u) for c, u in bad]

if __name__ == '__main__':
    main(sys.argv[1:])
