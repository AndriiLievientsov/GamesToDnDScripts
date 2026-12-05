# Диалоги по регионам (RU + EN) и указатель 00_Указатель.md
import os,collections
from common import *
import dlg as D
from build import region_of_area, is_comp, COMP, NOREG, BPREG, bp
DOUT=os.path.join(OUT,'Диалоги'); os.makedirs(DOUT,exist_ok=True)
final={}
for n,p in DL.items():
    if not p['states']: continue
    if is_comp(n): r=COMP[:2]
    else:
        c=collections.Counter()
        for a in dA.get(n,()):
            rr=region_of_area(a)
            if rr: c[rr]+=1
        if n.startswith('BP') and not c and P['bp_map']: c[BPREG[:2]]+=1
        r=c.most_common(1)[0][0] if c else NOREG[:2]
    for pa in P.get('prefer',[]):
        if pa in dA.get(n,()) and not is_comp(n):
            rr=region_of_area(pa)
            if rr: r=rr
            break
    fz=P.get('force',{}).get(n)
    if fz:
        from build import REG
        for rr in REG:
            if rr[1]==fz: r=rr[:2]
    final[n]=r
def spname(n):
    names=[]
    for c in spk.get(n,[]):
        x=crename(c)
        if x and x not in names: names.append(x)
    return names
if __name__=='__main__':
    groups=collections.defaultdict(list)
    TUT=('14','Обучение EE (туториал, не канон)')
    for n,r in final.items():
        if P['tutorial_prefix'] and n.startswith(P['tutorial_prefix']): r=TUT
        if P['city_region'] and r[0]==P['city_region']:
            c=collections.Counter(parent.get(a,a) for a in dA.get(n,()) if (region_of_area(a) or ('',))[0]==P['city_region'])
            d=c.most_common(1)[0][0] if c else 'AR0000'
            r=(r[0],f'{P["city_name"]} — {ext_label(d)}',d)
        groups[r].append(n)
    index=[]
    for r in sorted(groups):
        code,title=r[0],r[1]
        items=sorted(groups[r],key=lambda n:((spname(n) or ['я'+n])[0].lower(),n))
        parts=[f'# {code}. {title} — диалоги {LABEL} (RU/EN)\n',
         'Из файлов игры (dialog.tlk RU/EN + DLG). Формат: **[ФАЙЛ N]** — реплика NPC (состояние N); ниже — ответы игрока; `если:` — условие показа; `действие:` — скрипт; 📓 — запись в журнал; → куда ведёт ответ. Входные состояния — те, с которых NPC может начать разговор.\n',
         '## Содержание\n']
        for n in items: parts.append(f'- `{n}` — {", ".join(spname(n)[:3]) or "без говорящего"}')
        parts.append('')
        for n in items:
            sp=spname(n); ars=sorted(dA.get(n,()))
            where='; '.join(f'{a} {area_label(a)}' for a in ars[:6]) + (f' … ещё {len(ars)-6}' if len(ars)>6 else '')
            parts.append('\n---\n')
            body=D.render(DL[n],{},', '.join(sp[:4]))
            if where:
                head,_,rest=body.partition('\n')
                body=head+'\n'+f'*Где: {where}*'+('\n'+rest if rest else '')
            parts.append(body)
            index.append((n,', '.join(sp[:3]),f'{code}. {title}',len(DL[n]['states']),where[:120]))
        fn=f'{code}_{safe(title.split(" —")[0].split(",")[0])}'+(f'_{r[2]}' if len(r)>2 else '')+'.md'
        open(os.path.join(DOUT,fn),'w',encoding='utf-8').write('\n'.join(parts))
        print(fn, len(items), sum(len(x) for x in parts)//1024,'KB')
    idx=[f'# Указатель диалогов {LABEL}\n','Файл DLG → говорящий → раздел → число реплик NPC → где встречается.\n','| DLG | Говорящий | Раздел | Реплик | Где |','|---|---|---|---|---|']
    for n,s,r,k,w in sorted(index): idx.append(f'| `{n}` | {s} | {r} | {k} | {w} |')
    open(os.path.join(DOUT,'00_Указатель.md'),'w',encoding='utf-8').write('\n'.join(idx))
