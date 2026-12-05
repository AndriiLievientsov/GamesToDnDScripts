# Предметы (RU/EN + описания) и имена существ (RU/EN) — для глоссария и приложения Е
import os,pickle
from idx import *
from game_profile import OUT, LABEL, W as WK
tag=LABEL.replace(' ','')
rows=['код\tru (опознан)\ten (опознан)\tru (не опознан)\ten (не опознан)']
desc=[f'# Предметы {LABEL} — описания (опознанные)\n']
for n in key.names('ITM'):
    d=key.get(n,'ITM')
    if not d or d[:4]!=b'ITM ': continue
    gn,idn,ud,idd=U(d,8),U(d,0xc),U(d,0x50),U(d,0x54)
    r_id,e_id=ru(idn),en(idn)
    if not (r_id or ru(gn)): continue
    rows.append(f'{n}\t{r_id}\t{e_id}\t{ru(gn)}\t{en(gn)}'.replace('\n',' '))
    t=ru(idd) or ru(ud)
    if t and len(t)>40: desc.append(f'\n### {r_id or ru(gn)} ({e_id or en(gn)}) `{n}`\n\n'+t.strip()+'\n')
open(os.path.join(OUT,f'Предметы_{tag}_ru_en.tsv'),'w',encoding='utf-8').write('\n'.join(rows))
open(os.path.join(OUT,f'Предметы_{tag}_описания_ru.md'),'w',encoding='utf-8').write('\n'.join(desc))
cre=pickle.load(open(WK('cre.pkl'),'rb'))
seen=set(); cr=['код\tru\ten\tдиалог']
for c,v in sorted(cre.items()):
    k=(v['ru'],v['en'])
    if not v['ru'] or k in seen: continue
    seen.add(k); cr.append(f"{c}\t{v['ru']}\t{v['en']}\t{v['dlg']}")
open(os.path.join(OUT,f'Существа_имена_{tag}_ru_en.tsv'),'w',encoding='utf-8').write('\n'.join(cr))
print('предметов',len(rows)-1,'существ',len(cr)-1)
