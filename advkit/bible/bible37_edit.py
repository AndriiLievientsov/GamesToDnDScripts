import re,html
p='word/document.xml'; x=open(p,encoding='utf-8').read()
E_=lambda t:html.escape(t,quote=False)
T_=r'<w:t(?:\s[^>]*)?>'
def rep(old,new):
    global x
    assert old in x,old[:60]; x=x.replace(old,new,1)
rep('Версия 3.6 · 28.11.2026 · Часть I — v4.0, Часть II — v4.0, Часть III — v4.0: трилогия издана','Версия 3.7 · 05.12.2026 · Часть I — v4.1, Часть II — v4.1, Часть III — v4.6: трилогия издана')
rep('<w:t>список. Не писать: «Абазигал»</w:t>','<w:t>список и текст BG2 EE (3.3)</w:t>')
rep('«Знак Рассвета», «Полэксель-шкуросдир»</w:t>','«Знак Рассвета», «Полэксель-шкуросдир». «Теневые друиды» не пишутся только в Части III; в Части I — «теневые друиды», как в BG1 EE (решение автора 05.12.2026: исключение из 5.0, как «Подземье»)</w:t>')
i=x.index('Арты и карты издания Homebrewery (решение автора'); a=x.rfind('<w:p>',0,i); b=x.index('</w:p>',i)+6
para=x[a:b]
T=open('/home/claude/bib/paras.txt',encoding='utf-8').read().strip().split('\n')
m=re.search(r'<w:r>.*?</w:r>',para,re.S); run0=m.group(0)
pre=para[:para.index('<w:r>')]; 
def mk(t):
    run=re.sub(T_+r'.*?</w:t>','<w:t xml:space="preserve">'+E_(t)+'</w:t>',run0,flags=re.S).replace('<w:b/>','')
    return pre+run+'</w:p>'
x=x[:b]+''.join(mk(t) for t in T)+x[b:]
i=x.rfind('>3.6<'); a=max(x.rfind('<w:tr ',0,i),x.rfind('<w:tr>',0,i)); b=x.index('</w:tr>',i)+7; row=x[a:b]
txt=open('/home/claude/bib/row.txt',encoding='utf-8').read().strip()
new=row.replace('>3.6<','>3.7<',1).replace('>28.11.2026<','>05.12.2026<',1)
ts=list(re.finditer(T_+r'(.*?)</w:t>',new)); first=ts[2]
new=new[:first.start()]+'<w:t xml:space="preserve">'+E_(txt)+'</w:t>'+re.sub(T_+r'.*?</w:t>','<w:t></w:t>',new[first.end():])
x=x[:b]+new+x[b:]
open(p,'w',encoding='utf-8').write(x)
f='word/footer1.xml'; s=open(f,encoding='utf-8').read().replace('v2.7','v3.7'); open(f,'w',encoding='utf-8').write(s)
from lxml import etree; etree.fromstring(x.encode()); print('xml ok')
