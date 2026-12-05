import sys,os,json; sys.path.insert(0,'.')
import ie,bam
from PIL import Image
M=json.load(open('map.json',encoding='utf-8'))
for part,G,tsv in [('1',"~/mnt/Baldur's Gate - Enhanced Edition",'bg1_items.tsv'),('2',"~/mnt/Baldur's Gate II - Enhanced Edition",'bg2_items.tsv')]:
    G=os.path.expanduser(G); ie.GAME=G; bam._pv.clear()
    k=ie.Key(os.path.join(G,'chitin.key'),[G])
    T={l.split('\t')[0]:l.split('\t') for l in open(tsv,encoding='utf-8').read().split('\n')[1:] if l}
    od=f'icons_bg{part}'; os.makedirs(od,exist_ok=True)
    for row,rr in M[part].items():
        r=T[rr]; im=None
        for nm in (r[4],r[3]):
            if nm: im=bam.icon(k,nm)
            if im: src=nm; break
        bb=im.getbbox(); im=im.crop(bb)
        s=min(200/im.width,200/im.height); im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.LANCZOS)
        C=Image.new('RGBA',(200,200),(0,0,0,0)); C.alpha_composite(im,((200-im.width)//2,(200-im.height)//2))
        C.save(f'{od}/{rr}.png'); print(part,rr,src,bb)
