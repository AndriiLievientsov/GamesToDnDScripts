# -*- coding: utf-8 -*-
"""
aurora.py — чтение форматов движка Aurora (Neverwinter Nights 1 / EE).
Только чтение, файлы игры не изменяет.

Форматы: KEY V1 / BIFF V1, ERF V1.0/V1.1 (.mod .nwm .hak .erf), TLK V3.0, GFF V3.2/V3.3
(.dlg .jrl .uti .utc .are .git .ifo .utp и др.), 2DA V2.0.
"""
import os
import re
import struct

RESTYPES = {
    1: 'bmp', 3: 'tga', 4: 'wav', 6: 'plt', 7: 'ini', 8: 'mp3', 9: 'mpg', 10: 'txt',
    2002: 'mdl', 2009: 'nss', 2010: 'ncs', 2012: 'are', 2013: 'set', 2014: 'ifo',
    2015: 'bic', 2016: 'wok', 2017: '2da', 2018: 'tlk', 2022: 'txi', 2023: 'git',
    2024: 'bti', 2025: 'uti', 2026: 'btc', 2027: 'utc', 2029: 'dlg', 2030: 'itp',
    2031: 'btt', 2032: 'utt', 2033: 'dds', 2034: 'bts', 2035: 'uts', 2036: 'ltr',
    2037: 'gff', 2038: 'fac', 2039: 'bte', 2040: 'ute', 2041: 'btd', 2042: 'utd',
    2043: 'btp', 2044: 'utp', 2045: 'dft', 2046: 'gic', 2047: 'gui', 2048: 'css',
    2049: 'ccs', 2050: 'btm', 2051: 'utm', 2052: 'dwk', 2053: 'pwk', 2054: 'btg',
    2055: 'utg', 2056: 'jrl', 2057: 'sav', 2058: 'utw', 2059: '4pc', 2060: 'ssf',
    2061: 'hak', 2062: 'nwm', 2063: 'bik', 2064: 'ndb', 2065: 'ptm', 2066: 'ptt',
    2067: 'bak', 2068: 'dat', 2069: 'shd', 2070: 'xbc', 2071: 'wbm', 2072: 'mtr',
    2073: 'ktx', 2074: 'ttf', 2075: 'sql', 2076: 'tml', 2077: 'sq3', 2078: 'lod',
    2079: 'gif', 2080: 'png', 2081: 'jpg', 2082: 'caf', 2083: 'ids',
    9997: 'erf', 9998: 'bif', 9999: 'key',
}
EXT2TYPE = {v: k for k, v in RESTYPES.items()}

# Языки Aurora: id языка -> код
LANGS = {0: 'en', 1: 'fr', 2: 'de', 3: 'it', 4: 'es', 5: 'pl', 128: 'ko', 129: 'zh-t', 130: 'zh-s', 131: 'ja'}
LANG_ENC = {0: 'cp1252', 1: 'cp1252', 2: 'cp1252', 3: 'cp1252', 4: 'cp1252', 5: 'cp1250',
            128: 'cp949', 129: 'cp950', 130: 'cp936', 131: 'cp932'}


def ext(t):
    return RESTYPES.get(t, str(t))


def _cstr(b):
    return b.split(b'\0', 1)[0].decode('latin1')


# ---------------------------------------------------------------- KEY / BIF
class KeyFile:
    """KEY V1 + связанные BIF. root — корень игры (там, где папка data)."""

    def __init__(self, path, root):
        self.path, self.root = path, root
        with open(path, 'rb') as f:
            d = f.read()
        if d[:8] != b'KEY V1  ':
            raise ValueError('не KEY V1: %r' % d[:8])
        nbif, nkey, offfile, offkey = struct.unpack_from('<4I', d, 8)
        self.bifs = []
        for i in range(nbif):
            size, noff, nsize, drives = struct.unpack_from('<IIHH', d, offfile + 12 * i)
            name = _cstr(d[noff:noff + nsize]).replace('\\', '/')
            self.bifs.append(name)
        self.res = {}  # (resref, type) -> (bif_idx, res_idx)
        for i in range(nkey):
            o = offkey + 22 * i
            rr = _cstr(d[o:o + 16]).lower()
            t, rid = struct.unpack_from('<HI', d, o + 16)
            self.res[(rr, t)] = (rid >> 20, rid & 0xFFFFF)
        self._bifcache = {}

    def bif(self, idx):
        if idx not in self._bifcache:
            self._bifcache[idx] = Bif(os.path.join(self.root, self.bifs[idx]))
        return self._bifcache[idx]

    def get(self, resref, t):
        k = (resref.lower(), t if isinstance(t, int) else EXT2TYPE[t])
        if k not in self.res:
            return None
        bi, ri = self.res[k]
        return self.bif(bi).get(ri)

    def where(self, resref, t):
        k = (resref.lower(), t if isinstance(t, int) else EXT2TYPE[t])
        if k in self.res:
            return self.bifs[self.res[k][0]]
        return None


class Bif:
    def __init__(self, path):
        self.path = path
        self.f = open(path, 'rb')
        h = self.f.read(20)
        if h[:8] != b'BIFFV1  ':
            raise ValueError('не BIFFV1: %s %r' % (path, h[:8]))
        nvar, nfix, offvar = struct.unpack_from('<3I', h, 8)
        self.f.seek(offvar)
        tab = self.f.read(16 * nvar)
        self.entries = {}
        for i in range(nvar):
            rid, off, size, t = struct.unpack_from('<4I', tab, 16 * i)
            self.entries[rid & 0xFFFFF] = (off, size, t)

    def get(self, idx):
        off, size, t = self.entries[idx]
        self.f.seek(off)
        return self.f.read(size)


# ---------------------------------------------------------------- ERF (.mod .nwm .hak .erf)
class Erf:
    def __init__(self, path):
        self.path = path
        self.f = open(path, 'rb')
        h = self.f.read(160)
        self.ftype = h[:4].decode('latin1').strip()
        self.version = h[4:8].decode('latin1')
        (nlang, locsize, nent, offloc, offkey, offres, by, bd, descref) = struct.unpack_from('<9I', h, 8)
        rrlen = 32 if self.version == 'V1.1' else 16
        ksize = rrlen + 8
        self.f.seek(offkey)
        kd = self.f.read(ksize * nent)
        self.f.seek(offres)
        rd = self.f.read(8 * nent)
        self.res = {}
        self.order = []
        for i in range(nent):
            o = ksize * i
            rr = _cstr(kd[o:o + rrlen]).lower()
            rid, t, _ = struct.unpack_from('<IHH', kd, o + rrlen)
            off, size = struct.unpack_from('<II', rd, 8 * i)
            self.res[(rr, t)] = (off, size)
            self.order.append((rr, t))
        # Описание самого ERF (локализованные строки)
        self.description = {}
        self.f.seek(offloc)
        ld = self.f.read(locsize)
        p = 0
        for _ in range(nlang):
            if p + 8 > len(ld):
                break
            lid, sz = struct.unpack_from('<II', ld, p)
            self.description[lid] = ld[p + 8:p + 8 + sz].decode(LANG_ENC.get(lid, 'cp1252'), 'replace').rstrip('\0')
            p += 8 + sz

    def get(self, resref, t):
        k = (resref.lower(), t if isinstance(t, int) else EXT2TYPE[t])
        if k not in self.res:
            return None
        off, size = self.res[k]
        self.f.seek(off)
        return self.f.read(size)

    def of_type(self, t):
        t = t if isinstance(t, int) else EXT2TYPE[t]
        return [rr for rr, tt in self.order if tt == t]


# ---------------------------------------------------------------- TLK
class Tlk:
    FLAG_TEXT = 1

    def __init__(self, path, encoding=None):
        with open(path, 'rb') as f:
            self.d = f.read()
        if self.d[:8] != b'TLK V3.0':
            raise ValueError('не TLK V3.0: %r' % self.d[:8])
        self.lang, self.count, self.stroff = struct.unpack_from('<3I', self.d, 8)
        self.enc = encoding or LANG_ENC.get(self.lang, 'cp1252')

    def __len__(self):
        return self.count

    def get(self, ref):
        if ref is None or ref < 0 or ref >= self.count:
            return ''
        o = 20 + 40 * ref
        flags = struct.unpack_from('<I', self.d, o)[0]
        if not flags & 1:
            return ''
        soff, ssize = struct.unpack_from('<II', self.d, o + 28)
        b = self.d[self.stroff + soff:self.stroff + soff + ssize]
        return b.decode(self.enc, 'replace').rstrip('\0')

    def sound(self, ref):
        if ref is None or ref < 0 or ref >= self.count:
            return ''
        o = 20 + 40 * ref
        return _cstr(self.d[o + 4:o + 20])


class TxtTlk:
    """Текстовый TLK русификаторов (Parser_tlk): одна строка файла = одна строка TLK (strref = номер строки),
    кодировка cp1251, переводы строк записаны как \\n. Необязательный CSV-патч: "strref","звук","текст".
    Отсутствующие строки -> '' (тогда в выгрузке остаётся только EN)."""

    ESC = {'n': '\n', 't': '\t', '\\': '\\', '"': '"'}

    def __init__(self, path, patch=None, encoding='cp1251'):
        raw = open(path, encoding=encoding, newline='').read()
        lines = raw.split('\r\n') if '\r\n' in raw else raw.split('\n')
        if lines and lines[-1] == '':
            lines.pop()
        self.lines = lines
        self.patched = 0
        if patch:
            import csv
            with open(patch, encoding=encoding, newline='') as f:
                for row in csv.reader(f):
                    if len(row) >= 3 and row[0].strip().isdigit():
                        i = int(row[0])
                        while len(self.lines) <= i:
                            self.lines.append('')
                        self.lines[i] = row[2]
                        self.patched += 1
        self.count = len(self.lines)

    def __len__(self):
        return self.count

    @classmethod
    def _unesc(cls, s):
        return re.sub(r'\\(.)', lambda m: cls.ESC.get(m.group(1), m.group(0)), s)

    def get(self, ref):
        if ref is None or ref < 0 or ref >= self.count:
            return ''
        return self._unesc(self.lines[ref])


def open_tlk(path, patch=None):
    """TLK V3.0 (.tlk) или текстовый TLK русификатора (.txt)."""
    if path.lower().endswith('.txt'):
        return TxtTlk(path, patch)
    return Tlk(path)


# ---------------------------------------------------------------- GFF
class LocString:
    __slots__ = ('strref', 'subs')

    def __init__(self, strref, subs):
        self.strref, self.subs = strref, subs  # subs: {lang_id: text}

    def text(self, tlk=None, lang=0, alt_tlk=None):
        """Текст: встроенная строка нужного языка, иначе строка из TLK."""
        if lang in self.subs and self.subs[lang]:
            return self.subs[lang]
        if self.strref is not None and self.strref >= 0:
            if self.strref & 0x01000000:
                if alt_tlk is not None:
                    return alt_tlk.get(self.strref & 0xFFFFFF)
                return ''
            if tlk is not None:
                return tlk.get(self.strref)
        if 0 in self.subs:
            return self.subs[0]
        return next(iter(self.subs.values()), '')

    def __repr__(self):
        return 'LocString(%r,%r)' % (self.strref, self.subs)


class Gff:
    """Разбор GFF в словари/списки python. Struct -> dict с ключом '__type'."""

    def __init__(self, data, encoding='cp1252'):
        self.d = data
        self.enc = encoding
        self.ftype = data[:4].decode('latin1').strip()
        self.version = data[4:8].decode('latin1')
        (self.so, self.sc, self.fo, self.fc, self.lo, self.lc, self.fdo, self.fdc,
         self.fio, self.fic, self.lio, self.lic) = struct.unpack_from('<12I', data, 8)
        self.labels = [_cstr(data[self.lo + 16 * i:self.lo + 16 * i + 16]) for i in range(self.lc)]
        self.root = self.struct(0)

    def struct(self, idx):
        d = self.d
        stype, dof, fcount = struct.unpack_from('<3I', d, self.so + 12 * idx)
        out = {'__type': stype}
        if fcount == 1:
            idxs = [dof]
        else:
            idxs = struct.unpack_from('<%dI' % fcount, d, self.fio + dof) if fcount else []
        for fi in idxs:
            ftype, li, val = struct.unpack_from('<3I', d, self.fo + 12 * fi)
            out[self.labels[li]] = self.field(ftype, val, d, self.fo + 12 * fi + 8)
        return out

    def field(self, t, val, d, raw_off):
        fd = self.fdo
        if t == 0:
            return val & 0xFF
        if t == 1:
            return struct.unpack('<b', bytes([val & 0xFF]))[0]
        if t == 2:
            return val & 0xFFFF
        if t == 3:
            return struct.unpack('<h', struct.pack('<H', val & 0xFFFF))[0]
        if t == 4:
            return val
        if t == 5:
            return struct.unpack('<i', struct.pack('<I', val))[0]
        if t == 6:
            return struct.unpack_from('<Q', d, fd + val)[0]
        if t == 7:
            return struct.unpack_from('<q', d, fd + val)[0]
        if t == 8:
            return struct.unpack_from('<f', d, raw_off)[0]
        if t == 9:
            return struct.unpack_from('<d', d, fd + val)[0]
        if t == 10:
            n = struct.unpack_from('<I', d, fd + val)[0]
            return d[fd + val + 4:fd + val + 4 + n].decode(self.enc, 'replace')
        if t == 11:
            n = d[fd + val]
            return d[fd + val + 1:fd + val + 1 + n].decode('latin1')
        if t == 12:
            total, ref, cnt = struct.unpack_from('<IiI', d, fd + val)
            p = fd + val + 12
            subs = {}
            for _ in range(cnt):
                sid, n = struct.unpack_from('<iI', d, p)
                lang = sid // 2
                subs[lang] = d[p + 8:p + 8 + n].decode(LANG_ENC.get(lang, 'cp1252'), 'replace').rstrip('\0')
                p += 8 + n
            return LocString(None if ref == -1 else (ref & 0xFFFFFFFF if ref < 0 else ref), subs)
        if t == 13:
            n = struct.unpack_from('<I', d, fd + val)[0]
            return d[fd + val + 4:fd + val + 4 + n]
        if t == 14:
            return self.struct(val)
        if t == 15:
            n = struct.unpack_from('<I', d, self.lio + val)[0]
            idxs = struct.unpack_from('<%dI' % n, d, self.lio + val + 4)
            return [self.struct(i) for i in idxs]
        if t == 16:
            return struct.unpack_from('<4f', d, fd + val)
        if t == 17:
            return struct.unpack_from('<3f', d, fd + val)
        if t == 18:  # StrRef (EE)
            return struct.unpack_from('<I', d, fd + val + 4)[0] if val else val
        return ('?', t, val)


# ---------------------------------------------------------------- 2DA
class TwoDA:
    def __init__(self, data):
        txt = data.decode('cp1252', 'replace').replace('\r', '')
        lines = [l for l in txt.split('\n')]
        # строка 0: 2DA V2.0, строка 1 — default (может быть пустой), строка 2 — колонки
        i = 1
        while i < len(lines) and not lines[i].strip():
            i += 1
        if lines[i].strip().upper().startswith('DEFAULT'):
            i += 1
            while i < len(lines) and not lines[i].strip():
                i += 1
        self.cols = self._split(lines[i])
        self.rows = {}
        for l in lines[i + 1:]:
            if not l.strip():
                continue
            parts = self._split(l)
            try:
                rid = int(parts[0])
            except ValueError:
                continue
            row = {}
            for c, v in zip(self.cols, parts[1:]):
                row[c] = None if v == '****' else v
            self.rows[rid] = row

    @staticmethod
    def _split(l):
        return [m.group(1) if m.group(1) is not None else m.group(2)
                for m in re.finditer(r'"([^"]*)"|(\S+)', l)]

    def get(self, row, col, default=None):
        r = self.rows.get(row)
        if r is None:
            return default
        return r.get(col, default)


# ---------------------------------------------------------------- Ресурсы игры целиком
class Game:
    """Ресурсы базовой игры EE: ovr -> KEY (retail, base). Модули открываются отдельно."""

    def __init__(self, root):
        self.root = root
        self.keys = []
        for k in ('nwn_retail.key', 'nwn_base.key'):
            p = os.path.join(root, 'data', k)
            if os.path.exists(p):
                self.keys.append(KeyFile(p, root))
        self.ovr = {}
        od = os.path.join(root, 'ovr')
        if os.path.isdir(od):
            for fn in os.listdir(od):
                b, e = os.path.splitext(fn)
                if e[1:].lower() in EXT2TYPE:
                    self.ovr[(b.lower(), EXT2TYPE[e[1:].lower()])] = os.path.join(od, fn)

    def get(self, resref, t, extra=()):
        t = t if isinstance(t, int) else EXT2TYPE[t]
        for e in extra:  # модуль, хаки
            b = e.get(resref, t)
            if b is not None:
                return b
        p = self.ovr.get((resref.lower(), t))
        if p:
            with open(p, 'rb') as f:
                return f.read()
        for k in self.keys:
            b = k.get(resref, t)
            if b is not None:
                return b
        return None

    def where(self, resref, t):
        t = t if isinstance(t, int) else EXT2TYPE[t]
        if (resref.lower(), t) in self.ovr:
            return 'ovr'
        for k in self.keys:
            w = k.where(resref, t)
            if w:
                return w
        return None

    def twoda(self, name, extra=()):
        b = self.get(name, '2da', extra)
        return TwoDA(b) if b else None
