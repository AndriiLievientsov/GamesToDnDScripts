# Сборка полной карты области Infinity Engine (EE): KEY/BIF -> WED -> TIS v2 -> PVRZ (DXT) -> PNG
# python ie_area.py <папка игры> <папка результата> AR0300 AR0400 ...   (нужен Pillow: pip install pillow)
import struct,sys,os,zlib,io
from PIL import Image
G=sys.argv[1]; OUT=sys.argv[2]; AREAS=sys.argv[3:]
T_WED,T_TIS,T_PVRZ=0x3e9,0x3eb,0x404
key=open(os.path.join(G,'chitin.key'),'rb').read()
nb,nr,ob,orr=struct.unpack_from('<4I',key,8)
bifs=[]
for i in range(nb):
    ln,on,nl,loc=struct.unpack_from('<IIHH',key,ob+i*12)
    bifs.append(key[on:on+nl].rstrip(b'\0').decode().replace('\\','/'))
res={}
for i in range(nr):
    rr,t,loc=struct.unpack_from('<8sHI',key,orr+i*14)
    res[(rr.rstrip(b'\0').decode().upper(),t)]=loc
bcache={}
def bif(i):
    if i not in bcache:
        p=os.path.join(G,bifs[i])
        if not os.path.exists(p): p=os.path.join(G,'data',os.path.basename(bifs[i]))
        bcache[i]=open(p,'rb')
    return bcache[i]
def get(name,t):
    for d in ('override',):
        ext={T_WED:'WED',T_TIS:'TIS',T_PVRZ:'PVRZ'}.get(t,'ARE')
        for nm in (name+'.'+ext,(name+'.'+ext).lower()):
            p=os.path.join(G,d,nm)
            if os.path.exists(p): return open(p,'rb').read(),'file'
    loc=res.get((name.upper(),t))
    if loc is None: return None,None
    f=bif(loc>>20); f.seek(0); h=f.read(20)
    assert h[:8]==b'BIFFV1  ',h[:8]
    nf,nt,oe=struct.unpack_from('<3I',h,8)
    if t==T_TIS:
        ti=(loc>>14)&0x3f; f.seek(oe+nf*16); tb=f.read(nt*20)
        for k in range(nt):
            l,o,n,sz,ty,_=struct.unpack_from('<IIIIHH',tb,k*20)
            if ((l>>14)&0x3f)==ti: f.seek(o); return f.read(n*sz),('bif',sz)
    else:
        fi=loc&0x3fff; f.seek(oe); fb=f.read(nf*16)
        for k in range(nf):
            l,o,sz,ty,_=struct.unpack_from('<IIIHH',fb,k*16)
            if (l&0x3fff)==fi: f.seek(o); return f.read(sz),'bif'
    return None,None
def pvrz(name):
    d,_=get(name,T_PVRZ)
    if d is None: return None
    raw=zlib.decompress(d[4:])
    fmt=struct.unpack_from('<Q',raw,8)[0]; h,w=struct.unpack_from('<II',raw,24); md=struct.unpack_from('<I',raw,48)[0]
    data=raw[52+md:]
    four={7:b'DXT1',11:b'DXT5'}[fmt]
    dds=b'DDS '+struct.pack('<7I',124,0x1007,h,w,len(data),0,0)+b'\0'*44+struct.pack('<2I',32,4)+four+b'\0'*20+struct.pack('<I',0x1000)+b'\0'*16
    return Image.open(io.BytesIO(dds+data)).convert('RGBA')
os.makedirs(OUT,exist_ok=True)
for A in AREAS:
    wed,_=get(A,T_WED)
    if wed is None: print(A,'no WED');continue
    no,nd,oo=struct.unpack_from('<3I',wed,8)
    ovs=[]; v1=set()
    for k in range(no):
        w_,h_,ts_,utc,mv,otm_,olu_=struct.unpack_from('<HH8sHHII',wed,oo+k*24)
        ts_=ts_.rstrip(b'\0').decode()
        if not ts_: ovs.append(None);continue
        tis,info=get(ts_,T_TIS)
        if tis is None: ovs.append(None);continue
        if tis[:4]==b'TIS ':
            tl=struct.unpack_from('<I',tis,12)[0]; hs=struct.unpack_from('<I',tis,16)[0]; tis=tis[hs:]
        else: tl=info[1]
        if tl==5120: v1.add(ts_)
        ovs.append((w_,h_,ts_,otm_,olu_,tis))
    w,h,ts,otm,olu,tis=ovs[0]
    pages={}
    def tile(ts,tis,ti):
        if ts in v1:
            o=ti*5120
            if o+5120>len(tis): return None
            pal=tis[o:o+1024]; idx=tis[o+1024:o+5120]
            lut=[(pal[i*4+2],pal[i*4+1],pal[i*4],255) for i in range(256)]
            im=Image.new('RGBA',(64,64)); im.putdata([lut[b] for b in idx]); return im
        pg,px,py=struct.unpack_from('<iII',tis,ti*12)
        if pg<0: return None
        pn=ts[0]+ts[2:]+'%02d'%pg
        if pn not in pages: pages[pn]=pvrz(pn)
        return None if pages[pn] is None else pages[pn].crop((px,py,px+64,py+64))
    img=Image.new('RGBA',(w*64,h*64),(0,0,0,255))
    for y in range(h):
        for x in range(w):
            st,c,sec,fl=struct.unpack_from('<HHhB',wed,otm+(y*w+x)*10)
            prim=tile(ts,tis,struct.unpack_from('<H',wed,olu+st*2)[0])
            if prim is None: continue
            if not fl and prim.getextrema()[3][0]==255:
                img.paste(prim,(x*64,y*64)); continue
            cell=Image.new('RGBA',(64,64),(0,0,0,255))
            bits=[k for k in range(1,len(ovs)) if fl&(1<<k)] or [1]
            for k in bits:
                if k<len(ovs) and ovs[k]:
                    W,H,T2,O2,L2,TI2=ovs[k]
                    s2,c2,_,_=struct.unpack_from('<HHhB',wed,O2+((y%H)*W+(x%W))*10)
                    t2=tile(T2,TI2,struct.unpack_from('<H',wed,L2+s2*2)[0])
                    if t2: cell.paste(t2,(0,0))
            if fl and sec>=0:
                st2=tile(ts,tis,sec)
                if st2: cell.alpha_composite(st2)
            cell.alpha_composite(prim)
            img.paste(cell,(x*64,y*64))
    img=img.convert('RGB')
    p=os.path.join(OUT,'game_'+A+'.png'); img.save(p,optimize=False)
    print(A,ts,img.size,os.path.getsize(p)//1024,'K')
