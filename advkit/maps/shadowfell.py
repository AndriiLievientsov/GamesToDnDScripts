import numpy as np, cv2, math, random
from PIL import Image, ImageDraw, ImageFilter
from mapkit import Pen, save, PAPER, INK
random.seed(7); np.random.seed(7)
W,H=1400,2000
# фон: лиловая пустота
y=np.linspace(0,1,H)[:,None]; x=np.linspace(0,1,W)[None,:]
base=np.zeros((H,W,3),float)
c1=np.array([22,12,38]); c2=np.array([46,22,70]); c3=np.array([12,8,22])
t=(y*np.ones_like(x))
base=c1*(1-t[...,None])+c2*t[...,None]
n=cv2.GaussianBlur(np.random.rand(H//8,W//8),(0,0),3); n=cv2.resize(n,(W,H))
base+= (n[...,None]-0.5)*60*np.array([0.8,0.5,1.0])
# туманные полосы
for k in range(9):
    cy=random.randint(0,H); m=np.exp(-((np.arange(H)-cy)/random.randint(40,120))**2)[:,None]
    base+=m[...,None]*np.array([30,18,45])*random.uniform(.3,.8)
im=Image.fromarray(np.clip(base,0,255).astype('uint8'))
d=ImageDraw.Draw(im)
for _ in range(500):
    sx,sy=random.randint(0,W),random.randint(0,H); r=random.choice([1,1,1,2]); v=random.randint(140,230)
    d.ellipse([sx-r,sy-r,sx+r,sy+r],fill=(v,v-20,v+20 if v<235 else 255))
def island(cx,cy,w,h,depth,seed):
    rnd=random.Random(seed)
    top=[]; N=28
    for i in range(N):
        a=2*math.pi*i/N; rr=1+rnd.uniform(-.12,.12)
        top.append((cx+w/2*math.cos(a)*rr, cy+h/2*math.sin(a)*rr))
    L=Image.new('RGBA',(W,H),(0,0,0,0)); g=ImageDraw.Draw(L)
    # нижняя часть — скала, сужается вниз
    under=[(cx-w/2,cy)]
    steps=9
    for i in range(1,steps+1):
        f=i/steps; under.append((cx-w/2*(1-f)+rnd.uniform(-w*.05,w*.05), cy+depth*f+rnd.uniform(-10,10)))
    for i in range(steps,-1,-1):
        f=i/steps; under.append((cx+w/2*(1-f)+rnd.uniform(-w*.05,w*.05), cy+depth*f*0.92))
    g.polygon(under,fill=(34,26,44,255))
    for k in range(6):
        xx=cx+rnd.uniform(-w*.35,w*.35); g.line([(xx,cy+5),(xx+rnd.uniform(-15,15),cy+depth*rnd.uniform(.3,.8))],fill=(58,44,72,255),width=3)
    g.polygon(top,fill=(92,84,104,255))
    inner=[(cx+(p[0]-cx)*.86,cy-4+(p[1]-cy)*.78) for p in top]
    g.polygon(inner,fill=(118,110,130,255))
    for k in range(int(w*h/900)):
        px=cx+rnd.uniform(-w*.4,w*.4); py=cy+rnd.uniform(-h*.3,h*.3)
        if ((px-cx)/(w*.45))**2+((py-cy)/(h*.4))**2<1:
            r=rnd.randint(2,5); v=rnd.randint(85,140); g.ellipse([px-r,py-r*.6,px+r,py+r*.6],fill=(v,v-6,v+12,255))
    L=L.filter(ImageFilter.GaussianBlur(1.2)); im.alpha_composite(L) if im.mode=='RGBA' else None
    return L
im=im.convert('RGBA')
# островa: (cx,cy,w,h,depth)
IS=[(760,300,420,120,180),(980,520,300,90,150),(560,760,330,100,170),(880,1010,280,85,140),(470,1250,320,95,160),(720,1640,760,230,300)]
paths=[]
for i,(cx,cy,w,h,dp) in enumerate(IS):
    L=island(cx,cy,w,h,dp,i+3); im.alpha_composite(L)
d=ImageDraw.Draw(im)
# путь — пунктир прыжков
def dash(p,q):
    (x0,y0),(x1,y1)=p,q; mx,my=(x0+x1)/2+(-60 if x1>x0 else 60),(y0+y1)/2-60
    pts=[((1-t)**2*x0+2*(1-t)*t*mx+t*t*x1,(1-t)**2*y0+2*(1-t)*t*my+t*t*y1) for t in np.linspace(0,1,40)]
    for a,b in zip(pts[::2],pts[1::2]): d.line([a,b],fill=(236,224,196,255),width=7)
    x,y=pts[-1]; px,py=pts[-3]; ang=math.atan2(y-py,x-px)
    d.polygon([(x,y),(x-28*math.cos(ang-.45),y-28*math.sin(ang-.45)),(x-28*math.cos(ang+.45),y-28*math.sin(ang+.45))],fill=(236,224,196,255))
for a,b in zip(IS[:-1],IS[1:]):
    dash((a[0]+(60 if b[0]>a[0] else -60),a[1]+10),(b[0]+(-60 if b[0]>a[0] else 60),b[1]-25))
# водоём входа на верхнем острове
G=Image.new('RGBA',(W,H),(0,0,0,0)); gg=ImageDraw.Draw(G)
gg.ellipse([660,265,860,325],fill=(80,170,255,200)); G=G.filter(ImageFilter.GaussianBlur(8)); im.alpha_composite(G)
d.ellipse([685,275,835,315],fill=(110,200,255,255),outline=(200,235,255,255),width=3)
# круг рун на плато
cx,cy=720,1640
G=Image.new('RGBA',(W,H),(0,0,0,0)); gg=ImageDraw.Draw(G)
gg.ellipse([cx-170,cy-62,cx+170,cy+62],outline=(190,120,255,230),width=16); G=G.filter(ImageFilter.GaussianBlur(6)); im.alpha_composite(G)
d.ellipse([cx-160,cy-56,cx+160,cy+56],outline=(225,190,255,255),width=4)
for k in range(16):
    a=2*math.pi*k/16; d.line([(cx+150*math.cos(a),cy+52*math.sin(a)),(cx+170*math.cos(a),cy+60*math.sin(a))],fill=(225,190,255,255),width=3)
d.ellipse([cx-14,cy-22,cx+14,cy+4],fill=(230,230,240,255))  # Эйлин
# портал выхода
px,py=1000,1590
G=Image.new('RGBA',(W,H),(0,0,0,0)); gg=ImageDraw.Draw(G)
gg.ellipse([px-55,py-95,px+55,py+60],fill=(170,120,255,170)); G=G.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(G)
d.ellipse([px-40,py-80,px+40,py+50],outline=(235,215,255,255),width=6,fill=(60,30,90,255))
im=im.convert('RGB')
P=Pen(im,1.3)
P.title(60,30,'Царство Теней')
P.lab(66,175,'схема спуска','la','p')
P.key(1010,290,'9.6'); P.lab(760,420,'Синий водоём: вход',f='l')
P.lab(1030,800,'Острова в лиловой пустоте.\nГравитация понижена:\nпрыжки длиннее обычного','mm','i')
P.key(720,1530,'9.7'); P.lab(560,1790,'Круг рун:\nПесня Ночи','mm')
P.lab(1110,1450,'Портал выхода:\nк Величественной\nусыпальнице','mm')
save(im,'117_map_shadowfell_keys.jpg')
