# Локации: подписи, тексты осмотра, NPC, строки скриптов, переходы
import os,collections
from common import *
from build import region_of_area
STRACT={'DisplayString','DisplayStringHead','DisplayStringNoName','DisplayStringWait','DisplayStringHeadDead','DisplayStringNoNameHead','DisplayStringPoint','DisplayStringHeadOwner','DisplayStringPointLog','DisplayStringHeadNoLog','AddJournalEntry','EraseJournalEntry','FloatMessage'}
def named_npcs(a):
    out=[]
    for ac in A[a]['actors']:
        c=ac['cre']; v=cre.get(c)
        if not v: continue
        dl=ac['dlg'] or v['dlg']
        if dl and dl!='NONE' and dl in DL:
            s=f"{v['ru']} (`{dl}`)"
            if s not in out: out.append(s)
    return out
def scripted(a):
    out=[]
    for c,ars in cre_areas.items():
        if a in ars and not any(ac['cre']==c for ac in A[a]['actors']):
            v=cre.get(c)
            if v and v['dlg'] and v['dlg'] in DL:
                s=f"{v['ru']} (`{v['dlg']}`)"
                if s not in out: out.append(s)
    return out
def script_strings(scripts):
    out=[]
    for s in scripts:
        for act,i1,s1,s2 in B.get(s,[]):
            if act in STRACT and i1>0:
                t=ru(i1)
                if t: out.append((s,act,i1,t))
    return out
if __name__=='__main__':
    reg=collections.defaultdict(list)
    for a in A:
        r=region_of_area(a) or ('99','Прочие/служебные области')
        reg[r].append(a)
    L=[f'# Локации {LABEL} — из файлов карт (ARE)\n',
     'Для каждой области: метка, заметки на карте, тексты зон осмотра (литературные описания мест), кто здесь стоит с диалогом (из файла карты и появляющиеся по скриптам), строки из скриптов области (всплывающие фразы, записи журнала), переходы. Названия интерьеров определены автоматически по соседним подписям; «интерьер — …» значит, что точного названия нет.\n']
    for r in sorted(reg):
        L.append(f'\n## {r[0]}. {r[1]}\n')
        for a in sorted(reg[r], key=lambda x:(parent.get(x,x),x)):
            ar=A[a]
            L.append(f'\n### {a} — {area_label(a)}')
            notes=[ru(s) for _,_,s,_ in ar['notes'] if ru(s)]
            if notes: L.append('- Заметки на карте: '+'; '.join(dict.fromkeys(notes)))
            infos=[]
            for nm,s in ar['info']:
                t=ru(s).strip()
                if t and t not in infos: infos.append(t)
            for t in infos:
                if len(t)>60 or '\n' in t: L.append('- Осмотр: «'+t.replace('\n',' / ')+'»')
                else: L.append(f'- Подпись: {t}')
            n=named_npcs(a); s=scripted(a)
            if n: L.append('- NPC с диалогом: '+', '.join(n))
            if s: L.append('- Появляются по скриптам: '+', '.join(s[:25])+(' …' if len(s)>25 else ''))
            scr=[ar['script'] or a]
            for ac in ar['actors']:
                v=cre.get(ac['cre'])
                if v: scr+= [x for x in v['scripts'] if x and x!='NONE']
            seen=set()
            for s_,act,i1,t in script_strings(list(dict.fromkeys(scr))):
                if i1 in seen: continue
                seen.add(i1)
                L.append(f'- {"📓" if "Journal" in act else "💬"} {act} [{s_}]: «'+t.replace('\n',' / ')+'»')
            tr=sorted(set(d for _,d in ar['travel'] if d and d!=a))
            if tr: L.append('- Переходы: '+', '.join(tr))
    open(os.path.join(OUT,f'Локации_{LABEL.replace(" ","")}.md'),'w',encoding='utf-8').write('\n'.join(L))
    print('локации',len('\n'.join(L))//1024,'KB')
