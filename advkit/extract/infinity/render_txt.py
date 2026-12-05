# Тексты игры: экраны глав, сны, прочие экраны текста из 2DA (в т. ч. эпилоги), ролики, биографии, подсказки, строки скриптов вне карт
import os,re
from common import *
from render_loc import STRACT
def rows(n):
    d=key.get(n,'2DA')
    if not d: return []
    try: ls=ie.twoda(d).splitlines()[3:]
    except Exception: return []
    return [l.split() for l in ls if l.strip()]
def strs(n,skip_first=True):
    out=[]
    for r in rows(n):
        if r[0] in ('TICKS','SWITCH'): continue
        for c in (r[1:] if skip_first else r):
            if re.fullmatch(r'\d{3,6}',c):
                i=int(c); t=ru(i)
                if t and (i,t) not in out: out.append((i,t))
    return out
def block(i,t):
    e=en(i)
    s=f'**[{i}]**\n\n'+t.strip().replace('\r','')+'\n'
    if e and e!=t: s+='\n<details><summary>EN</summary>\n\n'+e.strip()+'\n\n</details>\n'
    return s
def splname(r):
    d=key.get(r,'SPL')
    return f'{ru(U(d,8))} ({en(U(d,8))})' if d else r
used=set()
L=[f'# Тексты {LABEL} — главы, сны, экраны, эпилоги, биографии, подсказки\n','Из файлов игры (2DA-таблицы экранов текста + dialog.tlk RU/EN). Номер в квадратных скобках — номер строки dialog.tlk.\n']
L.append('\n## Экраны глав (CHPTXT)\n')
for k in P['chapters']:
    n=f'CHPTXT{k}'; ss=strs(n)
    if ss:
        used.add(n); L.append(f'\n### Глава {k} (`{n}`)\n')
        for i,t in ss: L.append(block(i,t))
L.append('\n## Экраны глав, которые показывают скрипты (строки «CHAPTER …» в dialog.tlk)\n')
L.append('Часть экранов глав игра выводит не из CHPTXT, а из скриптов; здесь — все такие строки по номеру. Варианты одной главы зависят от выбора стороны (Теневые Воры / Бодхи).\n')
_shown=set(i for k in P['chapters'] for i,_ in strs(f'CHPTXT{k}'))
_i=0
while _i<200000:
    try: _e=en(_i)
    except Exception: break
    if _e is None and _i>120000: break
    if _e and re.match(r'\s*(CHAPTER [A-Z]+)\b',_e) and _i not in _shown:
        _t=ru(_i)
        if _t: L.append(f'\n### {_e.split()[0].title()} {_e.split()[1].title()}\n'); L.append(block(_i,_t))
    _i+=1
L.append('\n## Сны (DRMTXT)\n')
L.append('Если в профиле игры сны устроены иначе (кат-сцены, диалоги), они попадут в разделы «Прочие экраны текста» и «Строки из скриптов».\n')
for k in P['dreams']:
    n=f'DRMTXT{k}'; R={r[0]:r for r in rows(n)}
    if not R: continue
    used.add(n); L.append(f'\n### Сон {k} (`{n}`)\n')
    gp=R.get('GOOD_POWER',['','',''])[1]; bpw=R.get('BAD_POWER',['','',''])[1]
    done=False
    for lab_,row,pw in (('Хорошая репутация',R.get('GOOD_REPUTATION'),gp),('Плохая репутация',R.get('BAD_REPUTATION'),bpw)):
        if row and len(row)>2 and row[2].isdigit():
            done=True
            L.append(f'**{lab_}**' + (f' — дар: {splname(pw)}' if pw and pw!='NONE' else '') + '\n')
            L.append(block(int(row[2]),ru(int(row[2]))))
    if not done:
        for i,t in strs(n): L.append(block(i,t))
L.append('\n## Прочие экраны текста из таблиц 2DA (эпилоги, финалы, вставки)\n')
L.append('Все таблицы 2DA, где есть длинные тексты (от 250 знаков), кроме уже показанных выше.\n')
seen_i=set()
for n in key.names('2DA'):
    if n in used or n in ('LOADHINT','MOVIDESC'): continue
    ss=[(i,t) for i,t in strs(n,skip_first=False) if len(t)>=250 and i not in seen_i]
    if not ss: continue
    L.append(f'\n### `{n}`\n')
    for i,t in ss: seen_i.add(i); L.append(block(i,t))
L.append('\n## Описания роликов (MOVIDESC)\n')
for r in rows('MOVIDESC'):
    if len(r)>1 and r[1].isdigit(): L.append(f'- **{r[0]}**: {ru(int(r[1]))}')
L.append('\n## Биографии персонажей\n')
seen=set()
for c,v in sorted(cre.items(), key=lambda x:x[1]['ru']):
    b=v['bio']
    if b==0xffffffff or b in seen: continue
    t=ru(b)
    if len(t)<200 or not v['dlg']: continue
    seen.add(b)
    L.append(f'\n### {v["ru"]} ({v["en"]})\n'); L.append(block(b,t))
L.append('\n## Подсказки на экранах загрузки (LOADHINT)\n')
for i,t in strs('LOADHINT'): L.append(f'- [{i}] '+t.replace('\n',' '))
L.append('\n## Строки из скриптов вне карт (кат-сцены, предметы, общие скрипты)\n')
areas_scr=set(A)|set(a['script'] for a in A.values())
for sn in sorted(B):
    if sn in areas_scr: continue
    rows_=[(act,i1,ru(i1)) for act,i1,_,_ in B[sn] if act in STRACT and i1>0 and ru(i1)]
    if not rows_: continue
    ar=sorted(script_areas.get(sn,()))[:4]
    L.append(f'\n**`{sn}`**'+(f' — {", ".join(ar)}' if ar else ''))
    s2=set()
    for act,i1,t in rows_:
        if i1 in s2: continue
        s2.add(i1); L.append(f'- {"📓" if "Journal" in act else "💬"} [{i1}] '+t.replace('\n',' / '))
open(os.path.join(OUT,f'Тексты_игры_{LABEL.replace(" ","")}.md'),'w',encoding='utf-8').write('\n'.join(L))
print('тексты',len('\n'.join(L))//1024,'KB')
