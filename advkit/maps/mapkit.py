import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F='/home/claude/bg1/fonts/'; INK=(30,18,12); RED=(122,30,22); PAPER=(240,226,190)
SRC='/mnt/user-data/uploads/BG_3/Недостающие карты/'
def clean(path, white=205, extra=None, pins=True, grow=5, rects=(), rings=(), pinsz=25, paint=True, retex=True, gm=False):
    a=cv2.imread(path,cv2.IMREAD_COLOR)
    if a is None:
        a=cv2.cvtColor(np.asarray(Image.open(path).convert('RGB')),cv2.COLOR_RGB2BGR)
    b,g,r=[a[...,i].astype(int) for i in range(3)]
    mn=np.minimum(np.minimum(r,g),b); mx=np.maximum(np.maximum(r,g),b)
    wht=((mn>white)&(mx-mn<40)).astype('uint8')
    dark=(mx<60).astype('uint8')
    k=np.ones((7,7),'uint8')
    txt=wht&cv2.dilate(dark,k)
    # keep only clusters near text: grow and include outline
    m=cv2.dilate(txt,np.ones((grow*2+1,grow*2+1),'uint8'))
    if pins:
        yel=((r>190)&(g>130)&(b<110)&(r-b>110)).astype('uint8')
        cyan=((b>180)&(g>160)&(r<120)).astype('uint8')
        grn=((g>170)&(r<120)&(b<120)).astype('uint8')
        for q in (yel,cyan,grn): m|=cv2.dilate(q,np.ones((pinsz,pinsz),'uint8'))
    for cx,cy,rr in rings: cv2.circle(m,(cx,cy),rr,1,14)
    for x0,y0,x1,y1 in rects: m[y0:y1,x0:x1]=1
    if extra is not None: m|=extra
    if gm: m|=gm_mask(a)
    out=cv2.inpaint(a,m*255,9,cv2.INPAINT_TELEA)
    if retex:
        rng=np.random.default_rng(1)
        g=np.mean(a,axis=2); sd=cv2.blur(np.abs(g-cv2.blur(g,(9,9))),(41,41))
        n=rng.normal(0,1,a.shape[:2]); n=cv2.GaussianBlur(n,(3,3),0)*1.6
        mm=cv2.GaussianBlur(m.astype(float),(9,9),0)
        out=(out+ (n*np.clip(sd,4,22)*mm)[...,None]).clip(0,255).astype('uint8')
    if paint: out=paintify(out)
    return Image.fromarray(cv2.cvtColor(out,cv2.COLOR_BGR2RGB)), Image.fromarray(m*255)
def paintify(a):
    sm=cv2.edgePreservingFilter(a,flags=cv2.RECURS_FILTER,sigma_s=12,sigma_r=0.15)
    hsv=cv2.cvtColor(sm,cv2.COLOR_BGR2HSV).astype(float); hsv[...,2]=np.clip(hsv[...,2]*1.08,0,255)
    return cv2.cvtColor(hsv.astype('uint8'),cv2.COLOR_HSV2BGR)
def fonts(s=1.0):
    return dict(l=ImageFont.truetype(F+'ru-head-alegreyasc.ttf',int(44*s)),k=ImageFont.truetype(F+'ru-body-bold.ttf',int(40*s)),
      t=ImageFont.truetype(F+'ru-head-cormorantsc.ttf',int(96*s)),p=ImageFont.truetype(F+'ru-head-cormorantsc.ttf',int(60*s)),
      i=ImageFont.truetype(F+'ru-body-bolditalic.ttf',int(36*s)))
class Pen:
    def __init__(s,im,sc=1.0): s.im=im; s.d=ImageDraw.Draw(im); s.f=fonts(sc); s.sc=sc
    def key(s,x,y,t):
        d=s.d; w=d.textlength(t,font=s.f['k'])+38*s.sc; h=66*s.sc
        d.rounded_rectangle([x-w/2,y-h/2,x+w/2,y+h/2],radius=h/2,fill=RED,outline=PAPER,width=max(3,int(5*s.sc))); d.text((x,y+2),t,font=s.f['k'],fill=(252,244,228),anchor='mm')
    def lab(s,x,y,t,anc='mm',f='l'):
        if '\n' in t:
            h=s.d.multiline_textbbox((0,0),t,font=s.f[f],spacing=4)[3]
            v=anc[1]; anc=anc[0]+'a'
            if v=='m': y-=h/2
            elif v in 'bsd': y-=h
        s.d.multiline_text((x,y),t,font=s.f[f],fill=PAPER,anchor=anc,align='center',stroke_width=int(8*s.sc),stroke_fill=INK,spacing=4)
    def title(s,x,y,t,sub=None):
        s.d.text((x,y),t,font=s.f['t'],fill=PAPER,anchor='la',stroke_width=int(10*s.sc),stroke_fill=INK)
        if sub: s.lab(x+4,y+125*s.sc,sub,'la','i')
    def frame(s,box,t):
        x0,y0,x1,y1=box; s.d.rectangle(box,outline=(150,120,80),width=6)
        s.lab(x0+24,y0+18,t,'la','p')
def fit(im,w,h):
    im=im.copy(); im.thumbnail((w,h),Image.LANCZOS); return im
def save(im,name):
    im=im.convert('RGB')
    if max(im.size)>2400: im.thumbnail((2400,2400),Image.LANCZOS)
    im.save('/home/claude/m2/'+name,quality=86); print(name,im.size)

def land(im,W=2200,H=1500,bg=(0,0,0)):
    C=Image.new('RGB',(W,H),bg); t=fit(im,H,H); C.paste(t,((W-t.width)//2 if t.width>H else 0,(H-t.height)//2)); return C

def gm_mask(a, rmin=18, rmax=45):
    """маска кружков-номеров game-maps.com: белые/чёрные диски + цветные квадратики"""
    b,g,r=[a[...,i].astype(int) for i in range(3)]
    mn=np.minimum(np.minimum(r,g),b); mx=np.maximum(np.maximum(r,g),b)
    M=np.zeros(a.shape[:2],'uint8')
    for q in [((mn>195)&(mx-mn<50)),(mx<50)]:
        q=q.astype('uint8'); n,lab,st,cen=cv2.connectedComponentsWithStats(q,8)
        for i in range(1,n):
            x,y,w,h,ar=st[i]
            if rmin*2<=w<=rmax*2 and rmin*2<=h<=rmax*2 and 0.6<w/h<1.6 and ar>0.5*w*h:
                cv2.circle(M,(int(cen[i][0]),int(cen[i][1])),int(max(w,h)/2)+10,1,-1)
    sq=(((r>170)&(g<80)&(b<80))|((b>150)&(r>90)&(g<130)&(b-g>60))|((b>170)&(r<120)&(g<150))|((g>150)&(r<110)&(b<110))|((r>190)&(g>120)&(b<90))).astype('uint8')
    n,lab,st,cen=cv2.connectedComponentsWithStats(sq,8)
    for i in range(1,n):
        x,y,w,h,ar=st[i]
        if w<70 and h<70 and ar>20: cv2.rectangle(M,(x-8,y-8),(x+w+8,y+h+8),1,-1)
    wht=((mn>200)&(mx-mn<45)).astype('uint8')   # тонкие белые стрелки и точки
    n,lab,st,cen=cv2.connectedComponentsWithStats(wht,8)
    for i in range(1,n):
        x,y,w,h,ar=st[i]
        if ar<1500 and max(w,h)<260: M[lab==i]=1
    return cv2.dilate(M,np.ones((5,5),'uint8'))
