import pickle, re, os, collections
U=os.path.expanduser('~/mnt/Claude/BG3_распаковка'); ru,en=pickle.load(open(U+'/loca_pair.pkl','rb'))
norm=lambda s: s.lower().replace('ё','е')
W=collections.Counter()
for v in ru.values():
    for w in re.findall(r'[А-Яа-яЁё][а-яё\-’]+', v): W[norm(w)]+=1
pickle.dump(W, open(U+'/ru_words.pkl','wb'))
t=open(os.path.expanduser('~/w/model32.txt'),encoding='utf-8').read().split('\n')
C=collections.Counter(); where=collections.defaultdict(set)
for line in t:
    k,sec,txt=line.split('\t',2)
    for m in re.finditer(r'(?<![.!?…»:]\s)(?<!^)\b([А-ЯЁ][а-яё’\-]{2,})', txt):
        w=m.group(1)
        if norm(w) not in W: C[w]+=1; where[w].add(sec.split(' / ')[0][:30])
out=['%4d  %-22s %s'%(n,w,'; '.join(sorted(where[w]))[:90]) for w,n in C.most_common()]
open(os.path.expanduser('~/w/names_missing.txt'),'w',encoding='utf-8').write('\n'.join(out)); print(len(out)); print('\n'.join(out[:150]))
