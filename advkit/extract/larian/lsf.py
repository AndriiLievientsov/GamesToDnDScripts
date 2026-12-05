"""Читатель бинарного Larian LSF (LSOF v5-v7) -> дерево dict. Только python + lz4 + zstandard.
Узел: {'id': имя, 'attrs': {имя: значение}, 'children': [узлы]}.
TranslatedString -> ('TS', handle, version). UUID -> строка guid.
"""
import struct, sys, uuid, json
import lz4.block, lz4.frame, zstandard

def _dec(buf, usize, flags, chunked):
    m = flags & 0x0F
    if m == 0 or usize == 0: return buf
    if m == 2:
        if chunked: return lz4.frame.decompress(buf)
        return lz4.block.decompress(buf, uncompressed_size=usize)
    if m == 3: return zstandard.ZstdDecompressor().decompress(buf, max_output_size=usize)
    import zlib; return zlib.decompress(buf)

def read_lsf(path_or_bytes):
    d = path_or_bytes if isinstance(path_or_bytes, bytes) else open(path_or_bytes, 'rb').read()
    assert d[:4] == b'LSOF', d[:4]
    ver, = struct.unpack('<I', d[4:8]); p = 8
    if ver >= 5: p += 8
    else: p += 4
    if ver >= 6:
        f = struct.unpack('<10I', d[p:p+40]); p += 40
        sU, sD, kU, kD, nU, nD, aU, aD, vU, vD = f
        cflags = d[p]; p += 4; mfmt, = struct.unpack('<I', d[p:p+4]); p += 4
    else:
        f = struct.unpack('<8I', d[p:p+32]); p += 32
        sU, sD, nU, nD, aU, aD, vU, vD = f; kU = kD = 0
        cflags = d[p]; p += 4; mfmt, = struct.unpack('<I', d[p:p+4]); p += 4
    def take(u, dsk, chunked):
        nonlocal p
        n = dsk if dsk else u
        b = d[p:p+n]; p += n
        return _dec(b, u, cflags, chunked) if dsk else b
    names_b = take(sU, sD, False)
    chunk = ver >= 2
    nodes_b = take(nU, nD, chunk)
    attrs_b = take(aU, aD, chunk)
    vals_b = take(vU, vD, chunk)
    keys_b = take(kU, kD, chunk) if (kU or kD) else b''
    # имена
    names = []; q = 0
    nh, = struct.unpack_from('<I', names_b, q); q += 4
    for i in range(nh):
        c, = struct.unpack_from('<H', names_b, q); q += 2; lst = []
        for j in range(c):
            l, = struct.unpack_from('<H', names_b, q); q += 2
            lst.append(names_b[q:q+l].decode('utf-8', 'replace')); q += l
        names.append(lst)
    nm = lambda h: names[h >> 16][h & 0xFFFF]
    v3 = (mfmt == 1)
    nodes = []
    if v3:
        for i in range(len(nodes_b)//16):
            h, par, sib, fa = struct.unpack_from('<IiiI', nodes_b, i*16); nodes.append((nm(h), par, fa if fa != 0xFFFFFFFF else -1))
    else:
        for i in range(len(nodes_b)//12):
            h, fa, par = struct.unpack_from('<Iii', nodes_b, i*12); nodes.append((nm(h), par, fa))
    attrs = []
    if v3:
        for i in range(len(attrs_b)//16):
            h, tl, nxt, off = struct.unpack_from('<IIiI', attrs_b, i*16)
            attrs.append([nm(h), tl & 0x3F, tl >> 6, nxt, off])
    else:
        off = 0; cur = {}
        for i in range(len(attrs_b)//12):
            h, tl, ni = struct.unpack_from('<IIi', attrs_b, i*12)
            a = [nm(h), tl & 0x3F, tl >> 6, -1, off]; off += tl >> 6
            if ni + 1 in cur: attrs[cur[ni+1]][3] = i
            cur[ni+1] = i; attrs.append(a)
    def val(t, ln, off):
        b = vals_b[off:off+ln]
        if t in (20, 21, 22, 23, 29, 30): return b.rstrip(b'\0').decode('utf-8', 'replace')
        if t == 28 or t == 33:
            if ln >= 2 and ver >= 4:
                v, = struct.unpack_from('<H', b, 0); hl, = struct.unpack_from('<i', b, 2)
                return ('TS', b[6:6+hl].rstrip(b'\0').decode(), v)
            l1, = struct.unpack_from('<i', b, 0); txt = b[4:4+l1].rstrip(b'\0').decode('utf-8','replace')
            hl, = struct.unpack_from('<i', b, 4+l1); return ('TS', b[8+l1:8+l1+hl].rstrip(b'\0').decode(), txt)
        if t == 31:
            if len(b) < 16: return b.hex()
            b = bytes(b[:16]); b = b[:8] + bytes(b[8 + (i ^ 1)] for i in range(8))
            return str(uuid.UUID(bytes_le=b))
        fm = {1:'B',2:'h',3:'H',4:'i',5:'I',6:'f',7:'d',19:'?',24:'Q',26:'q',27:'b',32:'q'}
        if t in fm and len(b) >= struct.calcsize('<'+fm[t]): return struct.unpack_from('<'+fm[t], b)[0]
        if t in (8,9,10): return list(struct.unpack('<%di' % (ln//4), b))
        if 11 <= t <= 18: return list(struct.unpack('<%df' % (ln//4), b))
        return b.hex()
    tree = [{'id': n[0], 'attrs': {}, 'children': []} for n in nodes]
    roots = []
    for i, (name, par, fa) in enumerate(nodes):
        a = fa
        while a is not None and a >= 0 and a < len(attrs):
            an, t, ln, nxt, off = attrs[a]
            tree[i]['attrs'][an] = val(t, ln, off)
            a = nxt if v3 else attrs[a][3]
            if not v3 and a == -1: break
        if par >= 0: tree[par]['children'].append(tree[i])
        else: roots.append(tree[i])
    return roots

def walk(nodes):
    for n in nodes:
        yield n; yield from walk(n['children'])

if __name__ == '__main__':
    r = read_lsf(sys.argv[1])
    print(json.dumps(r, ensure_ascii=False, indent=1)[:int(sys.argv[2]) if len(sys.argv) > 2 else 3000])
