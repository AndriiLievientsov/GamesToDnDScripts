"""Читатель архивов Larian LSPK (v15-v18) — только python + lz4 + zstandard.
Использование:
  python lspk.py list  <pak> [фильтр]          — список файлов
  python lspk.py extract <pak> <outdir> [регэксп] — распаковать подходящие файлы
"""
import struct, sys, os, re, zlib
import lz4.block, lz4.frame, zstandard

def _decomp(data, flags, usize):
    m = flags & 0x0F
    if m == 0: return data
    if m == 1: return zlib.decompress(data)
    if m == 2:
        try: return lz4.block.decompress(data, uncompressed_size=usize)
        except Exception: return lz4.frame.decompress(data)
    if m == 3:
        return zstandard.ZstdDecompressor().decompress(data, max_output_size=usize)
    raise ValueError('метод сжатия %d' % m)

class Pak:
    def __init__(self, path):
        self.path = path
        f = open(path, 'rb'); self.f = f
        magic = f.read(4)
        if magic != b'LSPK': raise ValueError('не LSPK: %r' % magic)
        self.version, = struct.unpack('<I', f.read(4))
        if self.version >= 18:
            off, size, flags, prio = struct.unpack('<QIBB', f.read(14))
            f.read(16); self.parts, = struct.unpack('<H', f.read(2))
        else:
            off, size, flags, prio = struct.unpack('<QIBB', f.read(14))
            f.read(16); self.parts, = struct.unpack('<H', f.read(2))
        self.flags = flags
        f.seek(off)
        n, csize = struct.unpack('<II', f.read(8))
        esz = 272 if self.version >= 18 else 296
        raw = lz4.block.decompress(f.read(csize), uncompressed_size=esz * n)
        self.files = []
        for i in range(n):
            e = raw[i*esz:(i+1)*esz]
            name = e[:256].split(b'\0', 1)[0].decode('utf-8', 'replace')
            if self.version >= 18:
                o1, o2, part, fl, sod, us = struct.unpack('<IHBBII', e[256:272])
                o = o1 | (o2 << 32)
            else:
                o, sod, us, part, fl, crc, _ = struct.unpack('<QQQIIII', e[256:296])
            self.files.append((name, o, part, fl, sod, us))
    def partfile(self, part):
        if part == 0: return self.f
        base, ext = os.path.splitext(self.path)
        return open('%s_%d%s' % (base, part, ext), 'rb')
    def read(self, ent):
        name, o, part, fl, sod, us = ent
        pf = self.partfile(part); pf.seek(o); data = pf.read(sod)
        return _decomp(data, fl, us)

def main():
    cmd, pak = sys.argv[1], sys.argv[2]
    p = Pak(pak)
    if cmd == 'list':
        flt = sys.argv[3] if len(sys.argv) > 3 else ''
        print('# версия', p.version, 'файлов', len(p.files), 'частей', p.parts, file=sys.stderr)
        for e in p.files:
            if flt in e[0]: print(e[5], e[0])
    elif cmd == 'extract':
        out = sys.argv[3]; rx = re.compile(sys.argv[4]) if len(sys.argv) > 4 else None
        k = 0
        for e in p.files:
            if rx and not rx.search(e[0]): continue
            dst = os.path.join(out, e[0])
            if os.path.exists(dst) and os.path.getsize(dst) == e[5]: continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as g: g.write(p.read(e))
            k += 1
        print('распаковано', k, file=sys.stderr)
if __name__ == '__main__': main()
