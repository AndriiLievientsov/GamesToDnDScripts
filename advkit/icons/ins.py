import json,re,sys
M=json.load(open('/home/claude/ic12/map.json',encoding='utf-8'))
C='https://cdn.jsdelivr.net/gh/AndriiLievientsov/DnDPicture@master/'
def apply(src,dst,part,ver_from,ver_to):
    s=open(src,encoding='utf-8').read()
    i=s.find('## Е.1.'); j=s.find('## Е.2.',i); t=s[i:j]; n=0
    for row,rr in M[part].items():
        a='| **'+row+'** |'
        k=t.count(a); assert k>=1,row
        t=t.replace(a,f'| ![]({C}bg{part}/icons/{rr}.png){{height:8mm,vertical-align:middle,margin-right:1mm}} **{row}** |'); n+=k
    s=s[:i]+t+s[j:]
    s=s.replace(ver_from,ver_to)
    open(dst,'w',encoding='utf-8').write(s); print(dst[-60:],n)
if __name__=='__main__':
    apply(*sys.argv[1:6])
