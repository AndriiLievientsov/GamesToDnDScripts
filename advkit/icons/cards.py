import re,json
M=json.load(open('map.json',encoding='utf-8'))
def e3(s):
    i=s.find('## Е.3'); j=s.find('## Е.4',i); t=s[i:j]
    D={}
    for m in re.finditer(r'(?m)^(?:- )?\*\*(.+?)\*\*\s*(.+)$',t):
        nm=m.group(1).rstrip('.'); D[nm]=m.group(2)
    return D
def clean(x):
    x=re.split(r'\s(?:Где|Зачем):',x)[0].strip()
    return x
def e1(s):
    i=s.find('## Е.1.'); j=s.find('## Е.2.',i); R={}
    for l in s[i:j].split('\n'):
        m=re.match(r'^\| (?:!\[\]\([^)]*\)\{[^}]*\} )?\*\*(.+?)\*\* \| (.+?) \|',l)
        if m: R[m.group(1)]=m.group(2)
    return R
def norm(n): return re.sub(r'\s*\([A-Za-z’\' ]+\)','',n).strip(' .«»').lower()
out={}
for part,brew in [('1','/home/claude/p1/Врата_Балдура_I_Наследие_Баала_v4.1_Homebrewery.txt'),('2','/home/claude/p2/Врата_Балдура_II_Тени_Амна_и_Трон_Баала_v4.1_Homebrewery.txt')]:
    s=open(brew,encoding='utf-8').read(); D=e3(s); R=e1(s); cards=[]
    for row,rr in M[part].items():
        hit=None
        for nm,tx in D.items():
            n=norm(nm)
            if n and (n in norm(row) or norm(row).startswith(n)): hit=(nm,tx); break
        if hit: cards.append([row,rr,'E3',re.sub(r'\s*\([A-Za-z’\' ]+\)','',hit[0]),clean(hit[1])])
        elif part=='1':
            t=R.get(row,'')
            if re.search(r'квестов|расходник|по правилу|предметы$|^\+1|оружие \+1',t) or not t: cards.append([row,rr,'skip','',t])
            else: cards.append([row,rr,'E1',row,re.sub(r'\s*\(Е\.\d\)','',t)])
        else: cards.append([row,rr,'skip','',''])
    out[part]=cards
    for c in cards: print(part,c[2],'|',c[0][:45],'|',c[3][:30],'|',c[4][:150])
json.dump(out,open('cards.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
