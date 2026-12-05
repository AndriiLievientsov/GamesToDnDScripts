import struct, os
from game_profile import GAME, MOD, P
TYPES = {0x3e9:'WED',0x3ea:'CHU',0x3eb:'TIS',0x3ec:'MOS',0x3ed:'ITM',0x3ee:'SPL',0x3ef:'BCS',0x3f0:'IDS',
 0x3f1:'CRE',0x3f2:'ARE',0x3f3:'DLG',0x3f4:'2DA',0x3f5:'GAM',0x3f6:'STO',0x3f7:'WMP',0x3f8:'EFF',0x3f9:'BS',
 0x3fa:'CHR',0x3fb:'VVC',0x3fc:'VEF',0x3fd:'PRO',0x3fe:'BIO',0x3ff:'WBM',0x404:'PVRZ',0x405:'SQL',0x406:'PVRZ',
 0x408:'MENU',0x409:'TTF',0x40a:'PNG',0x44c:'BAH',0x802:'INI',0x803:'SRC',0x804:'MAZE',0x4:'WAV',0x1:'BMP',0x2:'MVE',0x3:'WAV',
 0x5:'WFX',0x6:'PLT',0x3e8:'BAM',0x7:'TGA'}
def _ci(path):
    # поиск файла без учёта регистра (Linux); на Windows сработает первая же проверка
    path=path.replace('\\','/')
    if os.path.exists(path): return path
    parts = path.split('/')
    cur = parts[0] or '/'
    if cur.endswith(':'): cur+='/'
    for p in parts[1:]:
        if not p: continue
        cand = os.path.join(cur,p)
        if os.path.exists(cand): cur=cand; continue
        found=None
        if os.path.isdir(cur):
            for n in os.listdir(cur):
                if n.lower()==p.lower(): found=os.path.join(cur,n); break
        if not found: return None
        cur=found
    return cur
class Key:
    def __init__(self, keypath, roots):
        d=open(keypath,'rb').read()
        nb,nr,ob,orr=struct.unpack_from('<4I',d,8)
        self.bifs=[]
        for i in range(nb):
            ln,no,nl,loc=struct.unpack_from('<IIHH',d,ob+i*12)
            self.bifs.append(d[no:no+nl].rstrip(b'\0').decode('latin1'))
        self.res={}
        for i in range(nr):
            o=orr+i*14
            name=d[o:o+8].rstrip(b'\0').decode('latin1').upper()
            t,loc=struct.unpack_from('<HI',d,o+8)
            self.res[(name,TYPES.get(t,hex(t)))]=loc
        self.roots=roots; self._bifcache={}
    def bifpath(self,i):
        p=self.bifs[i].replace('\\','/')
        for r in self.roots:
            for cand in (p, 'data/'+os.path.basename(p)):
                x=_ci(os.path.join(r,cand))
                if x: return x
        return None
    def _bif(self,i):
        if i not in self._bifcache:
            path=self.bifpath(i)
            if not path: raise FileNotFoundError(self.bifs[i])
            f=open(path,'rb'); h=f.read(20)
            assert h[:8]==b'BIFFV1  ', (path,h[:8])
            nf,nt,oe=struct.unpack_from('<3I',h,8)
            f.seek(oe); e=f.read(nf*16)
            ent={}
            for k in range(nf):
                loc,off,sz,t,_=struct.unpack_from('<IIIHH',e,k*16)
                ent[loc&0x3fff]=(off,sz)
            self._bifcache[i]=(f,ent)
        return self._bifcache[i]
    def get(self,name,typ):
        name=name.upper()
        for r in self.roots:
            ov=_ci(os.path.join(r,'override',name+'.'+typ))
            if ov: return open(ov,'rb').read()
        loc=self.res.get((name,typ))
        if loc is None: return None
        f,ent=self._bif(loc>>20)
        if (loc&0x3fff) not in ent: return None
        off,sz=ent[loc&0x3fff]
        f.seek(off); return f.read(sz)
    def names(self,typ):
        return sorted(n for (n,t) in self.res if t==typ)
class TLK:
    def __init__(self,path):
        d=open(path,'rb').read(); self.d=d
        self.n,self.off=struct.unpack_from('<II',d,10)
    def __call__(self,i):
        if i is None or i<0 or i>=self.n or i==0xffffffff: return ''
        fl,snd,vv,pi,o,l=struct.unpack_from('<H8sIIII',self.d,18+i*26)
        return self.d[self.off+o:self.off+o+l].decode('utf-8','replace')
    def sound(self,i):
        if i<0 or i>=self.n: return ''
        return struct.unpack_from('<H8s',self.d,18+i*26)[1].rstrip(b'\0').decode('latin1')
def resref(d,o): return d[o:o+8].split(b'\0')[0].decode('latin1').upper()
class Multi:
    # keys[0..] — по приоритету (мод, затем база); keys[-1] — всегда база (chitin.key)
    def __init__(self,keys): self.keys=keys
    def get(self,n,t):
        for k in self.keys:
            if (n.upper(),t) in k.res: return k.get(n,t)
        # файл только в override
        return self.keys[-1].get(n,t)
    def has(self,n,t): return any((n.upper(),t) in k.res for k in self.keys)
    def names(self,t):
        s=set()
        for k in self.keys: s|=set(k.names(t))
        return sorted(s)
    def src(self,n,t):
        for i,k in enumerate(self.keys):
            if (n.upper(),t) in k.res: return 'base' if i==len(self.keys)-1 else 'mod'
def load():
    keys=[]
    if MOD: keys.append(Key(os.path.join(MOD,'mod.key'),[MOD,GAME]))
    keys.append(Key(_ci(os.path.join(GAME,'chitin.key')),[GAME]))
    key=Multi(keys)
    root=MOD if (P.get('tlk_root')=='mod' and MOD) else GAME
    ru=TLK(_ci(os.path.join(root,'lang/ru_RU/dialog.tlk')))
    en=TLK(_ci(os.path.join(root,'lang/en_US/dialog.tlk')))
    return key,ru,en
def twoda(data):
    if data[:2]==b'\xff\xff':
        raise Exception('encrypted 2da')
    return data.decode('utf-8','replace')
