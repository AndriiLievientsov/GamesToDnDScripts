"""Чтение архивов Baldur's Gate 3 (.pak, LSPK версии 18): список файлов и извлечение.

    python bg3_pak.py list <архив.pak> [шаблон regex]            — файлы, чьи пути подходят под шаблон
    python bg3_pak.py extract <архив.pak> <путь в архиве> <выход> — извлечь один файл

Архив: заголовок LSPK; по смещению FileListOffset — число файлов и сжатый LZ4 список записей по
272 байта (имя 256, смещение 4+2, часть 1, флаги 1, размер на диске 4, размер 4). Данные сжаты
LZ4 (флаг 2), zlib (1) или не сжаты (0); часть > 0 лежит в файле <имя>_<часть>.pak.
"""
import sys, os, re, struct, zlib
import lz4.block

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')


def entries(path):
    with open(path, 'rb') as f:
        magic, ver, off, size = struct.unpack('<4sIQI', f.read(20))
        if magic != b'LSPK' or ver < 15:
            sys.exit(f'не LSPK v15+: {magic} {ver}')
        f.seek(off)
        n, csize = struct.unpack('<II', f.read(8))
        raw = lz4.block.decompress(f.read(csize), uncompressed_size=n * 272)
    out = []
    for i in range(n):
        e = raw[i * 272:(i + 1) * 272]
        name = e[:256].split(b'\0', 1)[0].decode('utf-8', 'replace')
        o1, o2, part, flags, disk, usize = struct.unpack('<IHBBII', e[256:272])
        out.append((name, o1 | (o2 << 32), part, flags, disk, usize))
    return out


def extract(path, entry, dst):
    name, off, part, flags, disk, usize = entry
    src = path if part == 0 else re.sub(r'\.pak$', f'_{part}.pak', path)
    with open(src, 'rb') as f:
        f.seek(off)
        data = f.read(disk)
    method = flags & 0x0F
    if method == 2:
        data = lz4.block.decompress(data, uncompressed_size=usize)
    elif method == 1:
        data = zlib.decompress(data)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    open(dst, 'wb').write(data)
    return len(data)


def main():
    cmd, path = sys.argv[1], sys.argv[2]
    es = entries(path)
    if cmd == 'list':
        rx = re.compile(sys.argv[3], re.I) if len(sys.argv) > 3 else None
        hits = [e for e in es if not rx or rx.search(e[0])]
        for e in hits:
            print(f'{e[5]:>10}  {e[0]}')
        print(f'— {len(hits)} из {len(es)}')
    elif cmd == 'extract':
        e = next((x for x in es if x[0] == sys.argv[3]), None)
        if not e:
            sys.exit('нет такого файла')
        print(f'{extract(path, e, sys.argv[4])} байт → {sys.argv[4]}')


if __name__ == '__main__':
    main()
