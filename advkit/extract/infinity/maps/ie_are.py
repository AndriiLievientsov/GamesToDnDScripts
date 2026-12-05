# Точки области для ключей N.M: персонажи (A), зоны (R0 ловушка, R1 осмотр, R2 переход -> код интерьера), контейнеры (C)
# python ie_are.py <папка игры> AR0300 AR0400 ...
import struct,sys,os
G=sys.argv[1]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ie_area.py'),encoding='utf-8').read().split("os.makedirs(OUT")[0].replace("G=sys.argv[1]; OUT=sys.argv[2]; AREAS=sys.argv[3:]",""))
T_ARE=0x3f2
def s(b): return b.split(b'\0')[0].decode('latin1')
def points(A):
    d,_=get(A,T_ARE); out=[]
    oa,na=struct.unpack_from('<IH',d,0x54); nr,orr=struct.unpack_from('<HI',d,0x5a)
    for i in range(na):
        o=oa+i*0x110; out.append(('A',s(d[o:o+32]),*struct.unpack_from('<hh',d,o+0x20),s(d[o+0x80:o+0x88])))
    for i in range(nr):
        o=orr+i*0xc4; t=struct.unpack_from('<H',d,o+0x20)[0]; x1,y1,x2,y2=struct.unpack_from('<4h',d,o+0x22)
        out.append(('R%d'%t,s(d[o:o+32]),(x1+x2)//2,(y1+y2)//2,s(d[o+0x38:o+0x40])))
    oc,nc=struct.unpack_from('<IH',d,0x70)
    for i in range(nc):
        o=oc+i*0xc0; out.append(('C',s(d[o:o+32]),*struct.unpack_from('<hh',d,o+0x20),''))
    return out
if __name__=='__main__':
    for A in sys.argv[2:]:
        print('==',A)
        for p in points(A): print(*p,sep='\t')
