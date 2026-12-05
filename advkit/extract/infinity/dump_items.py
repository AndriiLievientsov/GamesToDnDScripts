import sys,os,struct
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ie
G=os.path.expanduser(sys.argv[1]); out=sys.argv[2]
ie.GAME=G
k=ie.Key(os.path.join(G,'chitin.key'),[G])
ru=ie.TLK(os.path.join(G,'lang/ru_RU/dialog.tlk')); en=ie.TLK(os.path.join(G,'lang/en_US/dialog.tlk'))
rows=[]
for n in k.names('ITM'):
    d=k.get(n,'ITM')
    if not d or d[:4]!=b'ITM ': continue
    un,idn=struct.unpack_from('<II',d,8)
    inv=ie.resref(d,0x3a); gr=ie.resref(d,0x44); de=ie.resref(d,0x58)
    rows.append('\t'.join([n,ru(idn) or ru(un),en(idn) or en(un),inv,de,gr,str(struct.unpack_from('<H',d,0x1c)[0])]))
open(out,'w',encoding='utf-8').write('resref\tru\ten\tinv\tdesc\tground\ttype\n'+'\n'.join(rows))
print(len(rows))
