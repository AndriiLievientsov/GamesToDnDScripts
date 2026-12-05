"""Для каждой реплики NPC в книге — кандидаты из диалогов игры того же говорящего (по пересечению слов)."""
import os, re, sys, csv, collections, math, glob
sys.path.insert(0, os.path.expanduser('~/mnt/TTRPG novelization/01 Балдур Адаптация/3/v15 (3.2)/_рабочее/скрипты'))
import book as B, model as M, sync
DD=os.path.expanduser('~/mnt/TTRPG novelization/01 Балдур Адаптация/_данные_игры_BG3/Диалоги')
norm=lambda s: re.sub(r'[^а-я0-9 ]',' ',s.lower().replace('ё','е'))
stem=lambda w: w[:5] if len(w)>5 else w
rows=[]
for f in glob.glob(DD+'/_*.tsv'):
    for r in csv.reader(open(f,encoding='utf-8'),delimiter='\t',quoting=csv.QUOTE_NONE):
        if len(r)>=6 and r[0]!='файл': rows.append(r)
df=collections.Counter()
for r in rows:
    for w in set(map(stem,norm(r[4]).split())): df[w]+=1
N=len(rows); idf=lambda w: math.log(N/(1+df[w]))
E=B.build(); h1=h2=''; ctx=[]; out=[]
SPK=re.compile(r'(?:Реплика\s+)?([А-ЯЁ][а-яё]+)')
FIX={'Каги':'Кага','Минтары':'Минтара','Карлах':'Карлах','Лаэзель':'Лаэзель','Шэдоухарт':'Шэдоухарт','Жалка':'Жалк','Зевлора':'Зевлор','Уилла':'Уилл','Ратха':'Ратх','Демира':'Демир','Этель':'Этель','Майрины':'Майрина','Воло':'Воло','Мы':'Мы','Скажи':'','Астарион':'Астарион','Гейл':'Гейл'}
for e in E:
    if e[0]=='h1': h1=str(e[2] if len(e)>2 else e[1])
    if e[0]=='h2': h2=e[1]; ctx=[]
    t=sync.etext(e)
    if e[0]!='rep': ctx.append(t); continue
    lab=(e[2] or '') if len(e)>2 else ''
    m=SPK.search(lab.replace('Реплика','').strip()) if lab else None
    spk=m.group(1) if m else ''
    spk=FIX.get(spk, spk[:-1] if spk.endswith(('а','ы','я')) and len(spk)>4 else spk)
    q=collections.Counter(map(stem,norm(t).split()))
    qc=collections.Counter(map(stem,norm(' '.join(ctx[-4:])).split()))
    sc=[]
    for r in rows:
        if spk and spk.lower()[:4] not in r[2].lower(): continue
        ws=set(map(stem,norm(r[4]).split()))
        s=sum(idf(w) for w in q if w in ws)+0.3*sum(idf(w) for w in qc if w in ws)
        if s>0: sc.append((s/ (1+0.02*len(ws)), r))
    sc.sort(key=lambda x:-x[0])
    out.append('### %s / %s — %s\nКНИГА: %s'%(h1,h2,lab or '—',t))
    for s,r in sc[:4]: out.append('  [%s %s] %s: %s'%(r[0][:-4],r[1],r[2][:20],r[4][:230]))
    out.append('')
open(os.path.expanduser('~/w/rep_cands.md'),'w',encoding='utf-8').write('\n'.join(out)); print(len(out))
