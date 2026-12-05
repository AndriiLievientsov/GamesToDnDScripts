import struct,zlib
from PIL import Image
def frames(d):
    if d[:4]==b'BAMC': d=zlib.decompress(d[12:])
    sig=d[:8]
    if sig!=b'BAM V1  ': return sig,[]
    nf,nc,ck,of,op,ol=struct.unpack_from('<HBBIII',d,8)
    pal=[struct.unpack_from('<BBBB',d,op+i*4) for i in range(256)]
    res=[]
    for i in range(nf):
        w,h,cx,cy,o=struct.unpack_from('<HHhhI',d,of+i*12)
        rle=not (o&0x80000000); o&=0x7fffffff
        px=[];p=o
        while len(px)<w*h:
            b=d[p];p+=1
            if rle and b==ck:
                n=d[p]+1;p+=1;px+= [ck]*n
            else: px.append(b)
        px=px[:w*h]
        im=Image.new('RGBA',(w,h))
        im.putdata([(0,0,0,0) if (v==ck or (pal[v][0]==0 and pal[v][1]==255 and pal[v][2]==0)) else (pal[v][2],pal[v][1],pal[v][0],255) for v in px])
        res.append(im)
    return sig,res

import numpy as np
def _c565(c):
    r=(c>>11)&31; g=(c>>5)&63; b=c&31
    return np.stack([(r*255+15)//31,(g*255+31)//63,(b*255+15)//31],-1).astype(np.int32)
def dxt(data,w,h,fmt):
    bw,bh=(w+3)//4,(h+3)//4; bs=8 if fmt==7 else 16
    a=np.frombuffer(data[:bw*bh*bs],dtype=np.uint8).reshape(bh*bw,bs)
    out=np.zeros((bh*4,bw*4,4),np.uint8)
    cb=a[:,-8:] if bs==16 else a
    c0=cb[:,0].astype(np.int32)|(cb[:,1].astype(np.int32)<<8); c1=cb[:,2].astype(np.int32)|(cb[:,3].astype(np.int32)<<8)
    C0=_c565(c0); C1=_c565(c1)
    pal=np.zeros((len(a),4,4),np.int32); pal[:,0,:3]=C0; pal[:,1,:3]=C1; pal[:,:,3]=255
    gt=(c0>c1)|(bs==16)
    pal[:,2,:3]=np.where(gt[:,None],(2*C0+C1)//3,(C0+C1)//2)
    pal[:,3,:3]=np.where(gt[:,None],(C0+2*C1)//3,0)
    if bs==8: pal[:,3,3]=np.where(gt,255,0)
    idx=(cb[:,4:8].astype(np.uint32)); bits=idx[:,0]|(idx[:,1]<<8)|(idx[:,2]<<16)|(idx[:,3]<<24)
    ii=np.stack([(bits>>(2*j))&3 for j in range(16)],-1)
    px=np.take_along_axis(pal,ii[:,:,None].astype(np.int64).repeat(4,2),1)
    if bs==16:
        a0=a[:,0].astype(np.int32);a1=a[:,1].astype(np.int32)
        ab=np.zeros(len(a),np.uint64)
        for j in range(6): ab|=a[:,2+j].astype(np.uint64)<<np.uint64(8*j)
        ai=np.stack([((ab>>np.uint64(3*j))&np.uint64(7)).astype(np.int32) for j in range(16)],-1)
        ap=np.zeros((len(a),8),np.int32); ap[:,0]=a0; ap[:,1]=a1
        big=a0>a1
        for j in range(2,8):
            ap[:,j]=np.where(big,((8-j)*a0+(j-1)*a1)//7, 0)
        for j in range(2,6):
            ap[:,j]=np.where(big,ap[:,j],((6-j)*a0+(j-1)*a1)//5)
        ap[:,6]=np.where(big,ap[:,6],0); ap[:,7]=np.where(big,ap[:,7],255)
        px[:,:,3]=np.take_along_axis(ap,ai,1)
    px=px.reshape(bh,bw,4,4,4).transpose(0,2,1,3,4).reshape(bh*4,bw*4,4)
    return Image.fromarray(np.clip(px,0,255).astype(np.uint8)[:h,:w],'RGBA')
_pv={}
def pvrz(k,page):
    if page in _pv: return _pv[page]
    d=k.get('MOS%04d'%page,'GUI')
    d=zlib.decompress(d[4:])
    fmt=struct.unpack_from('<Q',d,8)[0]; h,w=struct.unpack_from('<II',d,24); ms=struct.unpack_from('<I',d,48)[0]
    im=dxt(d[52+ms:],w,h,fmt); _pv[page]=im; return im
def frames2(k,d):
    nf,nc,nb,of,oc,ob=struct.unpack_from('<6I',d,8)
    res=[]
    for i in range(nf):
        w,h,cx,cy,st,cnt=struct.unpack_from('<6H',d,of+i*12)
        im=Image.new('RGBA',(w,h),(0,0,0,0))
        for b in range(st,st+cnt):
            pg,sx,sy,bw,bh,dx,dy=struct.unpack_from('<7I',d,ob+b*28)
            im.paste(pvrz(k,pg).crop((sx,sy,sx+bw,sy+bh)),(dx,dy))
        res.append(im)
    return res
def icon(k,name):
    d=k.get(name,'BAM')
    if d is None: return None
    if d[:8]==b'BAM V2  ': f=frames2(k,d)
    else: f=frames(d)[1]
    return max(f,key=lambda x:x.size[0]*x.size[1]) if f else None
