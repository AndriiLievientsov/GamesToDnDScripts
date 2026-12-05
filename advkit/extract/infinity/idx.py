import ie,struct,re,collections,json
key,ru,en=ie.load()
base=key.keys[-1]
U=lambda d,o:struct.unpack_from('<I',d,o)[0]
H=lambda d,o:struct.unpack_from('<H',d,o)[0]
def wmp():
    # код области -> (файл WMP, строка подписи, строка подсказки, MOS, длинное имя); порядок — как на картах мира
    out={}
    for n in key.names('WMP'):
        d=key.get(n,'WMP')
        if not d: continue
        nm,om=U(d,8),U(d,12)
        for m in range(nm):
            mo=om+m*0xb8
            na,oa=U(d,mo+0x20),U(d,mo+0x24)
            for a in range(na):
                ao=oa+a*0xf0
                ar=ie.resref(d,ao); cap=U(d,ao+0x40); tip=U(d,ao+0x44)
                out.setdefault(ar,(n,cap,tip,ie.resref(d,ao+8),d[ao+0x10:ao+0x30].split(b'\0')[0].decode('latin1')))
    return out
def area(n):
    d=key.get(n,'ARE')
    r={'actors':[],'info':[],'travel':[],'notes':[],'containers':[],'doors':[],'script':ie.resref(d,0x94)}
    oa,na,nr,orr=U(d,0x54),H(d,0x58),H(d,0x5a),U(d,0x5c)
    for i in range(na):
        o=oa+i*0x110
        r['actors'].append(dict(name=d[o:o+32].split(b'\0')[0].decode('latin1'),dlg=ie.resref(d,o+0x48),cre=ie.resref(d,o+0x80),x=H(d,o+0x20),y=H(d,o+0x22)))
    for i in range(nr):
        o=orr+i*0xc4
        nm=d[o:o+32].split(b'\0')[0].decode('latin1'); t=H(d,o+0x20)
        if t==1: r['info'].append((nm,U(d,o+0x64)))
        elif t==2: r['travel'].append((nm,ie.resref(d,o+0x38)))
        r.setdefault('regions',[]).append((nm,t,struct.unpack_from('<4H',d,o+0x22),ie.resref(d,o+0x38) if t==2 else '',U(d,o+0x64) if t==1 else None))
    on,nn=U(d,0xc4),U(d,0xc8)
    for i in range(nn):
        o=on+i*0x34
        r['notes'].append((H(d,o),H(d,o+2),U(d,o+4),H(d,o+8)))
    oc,nc=U(d,0x70),H(d,0x74)
    for i in range(nc):
        o=oc+i*0xc0
        r['containers'].append(d[o:o+32].split(b'\0')[0].decode('latin1'))
    nd,od=U(d,0xa4),U(d,0xa8)
    for i in range(nd):
        o=od+i*0xc8
        r['doors'].append((d[o:o+32].split(b'\0')[0].decode('latin1'),U(d,o+0x98) if o+0x9c<=len(d) else 0))
    return r
if __name__=='__main__':
    w=wmp()
    for a,(m,c,t,sn,ln) in w.items(): print(a,m,sn,ln,'|',en(c),'|',ru(c))
