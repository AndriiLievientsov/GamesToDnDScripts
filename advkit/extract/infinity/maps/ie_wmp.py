# Карта мира: картинка + точки с русскими подписями (json)
# python ie_wmp.py <папка игры> <папка результата> [WORLDMAP WORLDM25 ...]   (BG2: WORLDMAP — Тени Амна, WORLDM25 — Трон Баала)
import struct,sys,os,io,zlib,json
from PIL import Image
G=sys.argv[1]; OUT=sys.argv[2]; MAPS=sys.argv[3:] or ['WORLDMAP']
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ie_area.py'),encoding='utf-8').read().split("os.makedirs(OUT")[0].replace("G=sys.argv[1]; OUT=sys.argv[2]; AREAS=sys.argv[3:]",""))
os.makedirs(OUT,exist_ok=True)
T_WMP,T_MOS=0x3f7,0x3ec
def getx(name,t):
    for nm in (name+'.WMP',name+'.wmp',name+'.MOS',name+'.mos'):
        p=os.path.join(G,'override',nm)
        if os.path.exists(p): return open(p,'rb').read()
    loc=res.get((name.upper(),t))
    if loc is None: return None
    f=bif(loc>>20); f.seek(0); h=f.read(20); nf,nt,oe=struct.unpack_from('<3I',h,8)
    fi=loc&0x3fff; f.seek(oe); fb=f.read(nf*16)
    for k in range(nf):
        l,o,sz,ty,_=struct.unpack_from('<IIIHH',fb,k*16)
        if (l&0x3fff)==fi: f.seek(o); return f.read(sz)
tlkp=[os.path.join(G,'lang',l,'dialog.tlk') for l in ('ru_RU','ru_ru')]
tlk=open([p for p in tlkp if os.path.exists(p)][0],'rb').read()
_,cnt,ostr=struct.unpack_from('<HII',tlk,8)
def S(i):
    if i<0 or i>=cnt: return ''
    fl,snd,v,p,o,l=struct.unpack_from('<H8sIIII',tlk,18+i*26); return tlk[ostr+o:ostr+o+l].decode('utf-8','replace')
for WM in MAPS:
    w=getx(WM,T_WMP)
    if not w: print(WM,'нет'); continue
    nm,om=struct.unpack_from('<II',w,8)
    for m in range(nm):
        o=om+m*184; mos=w[o:o+8].rstrip(b'\0').decode(); W,H,num,nstr,sx,sy,na,oa=struct.unpack_from('<8I',w,o+8)
        print('map',WM,m,mos,W,H,S(nstr),na)
        areas=[]
        for a in range(na):
            q=oa+a*240; ar=w[q:q+8].rstrip(b'\0').decode(); fl,seq,x,y,cap,tip=struct.unpack_from('<6I',w,q+0x30)
            areas.append((ar,x,y,S(cap),S(tip),fl))
        json.dump(areas,open(os.path.join(OUT,f'wmp_{WM}_{m}.json'),'w',encoding='utf-8'),ensure_ascii=False)
        for a in areas: print(*a,sep='\t')
        d=getx(mos,T_MOS)
        if d and d[:8]==b'MOS V2  ':
            Wm,Hm,nb_,ob_=struct.unpack_from('<4I',d,8); img=Image.new('RGB',(Wm,Hm)); pages={}
            for b in range(nb_):
                pg,sx2,sy2,bw,bh,dx,dy=struct.unpack_from('<7I',d,ob_+b*28); pn='MOS%04d'%pg
                if pn not in pages: pages[pn]=pvrz(pn)
                img.paste(pages[pn].crop((sx2,sy2,sx2+bw,sy2+bh)),(dx,dy))
            img.convert('RGB').save(os.path.join(OUT,f'worldmap_{WM}_{m}.png')); print('saved',img.size)
        else: print('MOS',d[:8] if d else None)
