# Квесты журнала по регионам
import os,collections
from common import *
import render_dlg as R
from build import region_of_area, NOREG
Q=collections.OrderedDict()
def add(title,ten,typ,src,reg,text,i):
    q=Q.setdefault(title,dict(en=ten,types=set(),src=[],regs=collections.Counter(),entries=[]))
    q['types'].add(typ)
    if src not in q['src']: q['src'].append(src)
    q['regs'][reg]+=1
    if i not in [e[0] for e in q['entries']]: q['entries'].append((i,typ,text))
NOT='Записи без заголовка'
for n,p in DL.items():
    reg=R.final.get(n,NOREG[:2])
    if P['tutorial_prefix'] and n.startswith(P['tutorial_prefix']): continue
    for t in p['trans']:
        if t['journal'] is None: continue
        i=t['journal']; full=ru(i); fe=en(i)
        if '\n' in full.strip():
            title=full.split('\n')[0].strip(); body=full[len(full.split('\n')[0]):].strip()
        else:
            title=NOT; body=full.strip()
        add(title,fe.split('\n')[0].strip() if title!=NOT else '',t['jtype'] or 'note',n,reg,body,i)
for sn,acts in B.items():
    for act,i1,_,_ in acts:
        if act=='AddJournalEntry' and i1>0 and ru(i1):
            full=ru(i1); title=full.split('\n')[0].strip() if '\n' in full.strip() else NOT
            ars=script_areas.get(sn,()) or ([sn] if sn in A else [])
            rr=collections.Counter(region_of_area(a) for a in ars if region_of_area(a))
            reg=rr.most_common(1)[0][0] if rr else NOREG[:2]
            add(title,en(i1).split('\n')[0].strip() if title!=NOT else '','script',sn,reg,full[len(title):].strip() if title!=NOT else full,i1)
def spk_names(srcs):
    out=[]
    for s in srcs:
        for c in spk.get(s,[]):
            v=cre.get(c)
            if v and v['ru'] not in out: out.append(v['ru'])
    return out
by=collections.defaultdict(list)
for t,q in Q.items():
    by[q['regs'].most_common(1)[0][0]].append((t,q))
L=[f'# Квесты {LABEL} по регионам — из файлов игры\n','Квест = заголовок записи журнала (первая строка). Для каждого: английское название, кто/что ставит записи (диалоги NPC и скрипты), сколько записей, есть ли закрытие. Ниже — все записи по порядку номеров строк. Названия — как в русской локализации игры (сверять с глоссарием Библии).\n']
summary=['| Регион | Квестов |','|---|---|']
for reg in sorted(by):
    items=sorted(by[reg],key=lambda x:x[0])
    summary.append(f'| {reg[0]}. {reg[1]} | {len(items)} |')
    L.append(f'\n## {reg[0]}. {reg[1]}\n')
    for t,q in items:
        who=spk_names(q['src'])
        closed='закрывается' if 'solved' in q['types'] else ('заметка' if q['types']<= {'note','script'} else 'не закрывается в журнале')
        L.append(f'\n### {t or "(без заголовка)"} / {q["en"]}')
        L.append(f'- Источник: {", ".join(who[:6]) or "—"} (`{", ".join(q["src"][:6])}`) · записей: {len(q["entries"])} · {closed}')
        for i,typ,body in sorted(q['entries']):
            L.append(f'  - [{i}] *{typ}*: '+body.replace('\n',' ')[:600])
L.insert(2,'\n'.join(summary)+'\n')
open(os.path.join(OUT,f'Квесты_по_регионам_{LABEL.replace(" ","")}.md'),'w',encoding='utf-8').write('\n'.join(L))
print('квестов',len(Q))
