# Регионы, существа, кто какой диалог говорит. Регионы — из профиля (BG1: вручную; BG2: по картам мира).
import os,re,struct,pickle,collections,sys
from collections import deque
from idx import *
from game_profile import P, W as WK
A=pickle.load(open(WK('areas.pkl'),'rb'))
Wm=wmp()
# ---------- regions
if P['regions']:
    REG=list(P['regions'])
    WILD=('09','Дикие земли',[]); EEREG=('10','Персонажи EE — личные квесты (области OH)',[])
    COMP=('11','Спутники — личные диалоги, уход из отряда, перепалки',[]); BPREG=('12','Чёрные Ямы (отдельная кампания EE)',[])
    NOREG=('13','Без привязки к карте (кат-сцены, скрипты, служебные)',[])
else:
    REG=[]; byname={}
    for mp in P['auto_maps']:
        for a,v in Wm.items():
            if v[0]!=mp: continue
            t=ru(v[1]).strip() if v[1]!=0xffffffff else ''
            t=P['group'].get(a) or t or a
            if t in byname: byname[t][2].append(a); continue
            code='%02d'%(len(REG)+1)
            tag=' (Трон Баала)' if mp.endswith('25') else ''
            byname[t]=(code,t+tag,[a]); REG.append(byname[t])
    for code,nm,exts in P.get('extra',[]): REG.append((code,nm,list(exts)))
    for a,t in P.get('attach',{}).items():
        for r in REG:
            if r[1]==t: r[2].append(a)
    WILD=('80','Прочие области карт мира',[]); EEREG=('91','Персонажи EE — личные квесты (области OH)',[])
    COMP=('90','Спутники — личные диалоги, уход из отряда, перепалки',[]); BPREG=('92','Чёрные Ямы (отдельная кампания EE)',[])
    NOREG=('99','Без привязки к карте — служебные, неиспользуемые и остатки BG1',[])
ext2reg={}
for code,nm,exts in REG:
    for e in exts: ext2reg[e]=(code,nm)
for e in A:
    if e in Wm and Wm[e][0] in P['wild_maps'] and e.startswith('AR') and e not in ext2reg: ext2reg[e]=WILD[:2]
parent={}
q=deque()
for e in ext2reg: parent[e]=e; q.append(e)
while q:
    a=q.popleft()
    for _,dst in A.get(a,{'travel':[]})['travel']:
        if dst in A and dst not in parent: parent[dst]=parent[a]; q.append(dst)
bp=set(a for a,v in Wm.items() if P['bp_map'] and v[0]==P['bp_map'])
def region_of_area(a):
    if a.startswith('OH'): return EEREG[:2]
    if a in parent: return ext2reg[parent[a]]
    if a.startswith('AR') and a[2:4].isdigit():
        if P['bp_map'] and a in bp: return BPREG[:2]
        ex='AR'+a[2:4]+'00'
        if ex in ext2reg: return ext2reg[ex]
    return None
STEMS=P['comp_stems']
def is_comp(n):
    if n.startswith('BP'): return False
    for s in STEMS:
        if P['comp_strict']:
            if re.match(r'^B?'+s+r'(25)?(J|P|A|D|B)?\d?$', n): return True
        elif re.match(r'^B?'+s, n): return True
    return False
if __name__=='__main__':
    cre={}
    for c in key.names('CRE'):
        d=key.get(c,'CRE')
        if not d or d[:8]!=b'CRE V1.0': continue
        cre[c]=dict(ru=ru(U(d,8)),en=en(U(d,8)),dlg=ie.resref(d,0x2cc),bio=U(d,0x1cc),
            scripts=[ie.resref(d,o) for o in (0x248,0x250,0x258,0x260,0x268)])
    pickle.dump(cre,open(WK('cre.pkl'),'wb'))
    spk=collections.defaultdict(set); dlg_areas=collections.defaultdict(set)
    for c,v in cre.items():
        if v['dlg'] and v['dlg']!='NONE': spk[v['dlg']].add(c)
    for a,r in A.items():
        for ac in r['actors']:
            c=ac['cre']
            dl=ac['dlg'] or (cre.get(c,{}).get('dlg',''))
            if dl and dl!='NONE':
                dlg_areas[dl].add(a); spk[dl].add(c)
    assign={}
    for n in key.names('DLG'):
        if is_comp(n): assign[n]=COMP[:2]; continue
        regs=collections.Counter()
        for a in dlg_areas.get(n,()):
            r=region_of_area(a)
            if r: regs[r]+=1
        if n.startswith('BP') and not regs and P['bp_map']: regs[BPREG[:2]]+=1
        assign[n]=regs.most_common(1)[0][0] if regs else NOREG[:2]
    pickle.dump((assign,{k:sorted(v) for k,v in spk.items()},{k:sorted(v) for k,v in dlg_areas.items()},parent,ext2reg),open(WK('assign.pkl'),'wb'))
    print('регионов',len(REG)); print(collections.Counter(v for v in assign.values()).most_common(12))
