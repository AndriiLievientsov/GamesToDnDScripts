"""Цитаты книги (вслух, реплики, «…» ≥ 8 слов) -> ближайший текст игры (диалоги, книги, журнал)."""
import pickle, re, os, collections, difflib
U=os.path.expanduser('~/mnt/Claude/BG3_распаковка'); ru,en=pickle.load(open(U+'/loca_pair.pkl','rb'))
norm=lambda s: re.sub(r'[^а-я0-9 ]',' ',s.lower().replace('ё','е'))
toks=lambda s: norm(s).split()
# индекс по 3-словным шинглам
idx=collections.defaultdict(set); keys=[]
for k,v in ru.items():
    w=toks(v)
    if len(w)<5: continue
    i=len(keys); keys.append(k)
    for j in range(len(w)-2): idx[' '.join(w[j:j+3])].add(i)
t=open(os.path.expanduser('~/w/model32.txt'),encoding='utf-8').read().split('\n')
Q=[]
for line in t:
    kind,sec,txt=line.split('\t',2)
    cands=[]
    if kind in('rep','aloud'): cands=[txt]
    cands+=re.findall(r'«([^«»]{40,})»',txt)
    for c in cands:
        if len(toks(c))>=8: Q.append((kind,sec,c))
res=[]
for kind,sec,c in Q:
    w=toks(c); cnt=collections.Counter()
    for j in range(len(w)-2):
        for i in idx.get(' '.join(w[j:j+3]),()): cnt[i]+=1
    if not cnt: res.append((0,kind,sec,c,'','')); continue
    i,n=cnt.most_common(1)[0]; g=ru[keys[i]]
    r=difflib.SequenceMatcher(None,norm(c),norm(g)).ratio()
    res.append((round(n/max(1,len(w)-2),2),kind,sec,c,g,keys[i],round(r,2)))
res.sort(key=lambda x:-x[0])
with open(os.path.expanduser('~/w/quotes.tsv'),'w',encoding='utf-8') as f:
    for r in res: f.write('\t'.join(map(str,r))+'\n')
hist=collections.Counter(min(9,int(r[0]*10)) for r in res); print(len(Q), sorted(hist.items()))
