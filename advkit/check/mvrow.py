import re,sys
def move(src,dst,page,n=1):
    s=open(src,encoding='utf-8').read()
    m=re.match(r'```metadata\n.*?\n```\n\n```css\n(.*?)```\n\n',s,re.S); head=s[:m.end()]; body=s[m.end():]
    P=re.split(r'(?m)^(?=\\page)',body); a=P[page-1]; b=P[page]
    L=a.split('\n'); idx=[i for i,l in enumerate(L) if l.startswith('| ') and not l.startswith('| Предмет')]
    take=idx[-n:]; rows=[L[i] for i in take]
    for i in reversed(take): del L[i]
    P[page-1]='\n'.join(L)
    B=b.split('\n'); k=next(i for i,l in enumerate(B) if l.startswith('|:--'))
    B[k+1:k+1]=rows; P[page]='\n'.join(B)
    open(dst,'w',encoding='utf-8').write(head+''.join(P)); print('moved',len(rows),'from p',page,'to p',page+1)
if __name__=='__main__': move(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))

def back(src,dst,page,n=1):
    """переносит n первых строк таблицы со страницы page в конец последней таблицы страницы page-1"""
    s=open(src,encoding='utf-8').read()
    m=re.match(r'```metadata\n.*?\n```\n\n```css\n(.*?)```\n\n',s,re.S); head=s[:m.end()]; body=s[m.end():]
    P=re.split(r'(?m)^(?=\\page)',body); a=P[page-2]; b=P[page-1]
    B=b.split('\n'); k=next(i for i,l in enumerate(B) if l.startswith('|:--'))
    rows=B[k+1:k+1+n]; assert all(r.startswith('| ') for r in rows); del B[k+1:k+1+n]
    L=a.split('\n'); last=max(i for i,l in enumerate(L) if l.startswith('| '))
    L[last+1:last+1]=rows
    P[page-2]='\n'.join(L); P[page-1]='\n'.join(B)
    open(dst,'w',encoding='utf-8').write(head+''.join(P)); print('moved back',n,'from p',page,'to p',page-1)
