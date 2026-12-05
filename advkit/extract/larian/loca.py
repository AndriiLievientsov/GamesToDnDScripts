"""Читатель .loca (LOCA): handle -> строка. Снимает разметку <LSTag ...>, <br>."""
import struct, re, sys
TAG = re.compile(r'<LSTag[^>]*>|</LSTag>|<i>|</i>|<b>|</b>')
def read_loca(path, clean=True):
    d = open(path, 'rb').read()
    assert d[:4] == b'LOCA', d[:4]
    n, toff = struct.unpack('<II', d[4:12])
    pos = 12; ents = []
    for i in range(n):
        key = d[pos:pos+64].split(b'\0',1)[0].decode(); ver, ln = struct.unpack('<HI', d[pos+64:pos+70])
        ents.append((key, ver, ln)); pos += 70
    out = {}; p = toff
    for key, ver, ln in ents:
        s = d[p:p+ln].rstrip(b'\0').decode('utf-8', 'replace'); p += ln
        if clean: s = TAG.sub('', s).replace('<br>', '\n')
        out[key] = s
    return out
if __name__ == '__main__':
    m = read_loca(sys.argv[1]); print(len(m))
    for k in list(m)[:5]: print(k, m[k][:100])
