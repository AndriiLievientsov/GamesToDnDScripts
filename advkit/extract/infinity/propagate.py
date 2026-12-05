# Где звучит каждый диалог: распространение областей через скрипты (CreateCreature, кат-сцены) и переходы диалогов.
import pickle,re,collections
from idx import *
import bcs, dlg as D
from build import is_comp
from game_profile import W as WK
A=pickle.load(open(WK('areas.pkl'),'rb')); cre=pickle.load(open(WK('cre.pkl'),'rb'))
assign,spk,dlg_areas,parent,ext2reg=pickle.load(open(WK('assign.pkl'),'rb'))
spk={k:set(v) for k,v in spk.items()}
script_areas=collections.defaultdict(set); cre_areas=collections.defaultdict(set); dA=collections.defaultdict(set)
for a,r in A.items():
    if r['script']: script_areas[r['script']].add(a)
    script_areas[a].add(a)
    for ac in r['actors']:
        cre_areas[ac['cre']].add(a)
for k,v in dlg_areas.items(): dA[k]|=set(v)
B={n:bcs.actions(n) for n in key.names('BCS')}
DL={}
for n in key.names('DLG'):
    try: p=D.parse(n)
    except Exception as e: print('DLG пропущен',n,e); p=None
    if p: DL[n]=p
CC=re.compile(r'CreateCreature\w*\(\s*"(\w+)"',re.I); CS=re.compile(r'StartCutScene\w*\(\s*"(\w+)"',re.I)
for it in range(6):
    ch=0
    for c,v in cre.items():
        for s in v['scripts']:
            if s and s!='NONE' and cre_areas.get(c):
                before=len(script_areas[s]); script_areas[s]|=cre_areas[c]; ch+=len(script_areas[s])-before
    for s,acts in B.items():
        ars=script_areas.get(s)
        if not ars: continue
        for a in acts:
            if a[0].startswith('CreateCreature') and a[2]:
                c=a[2].upper(); before=len(cre_areas[c]); cre_areas[c]|=ars; ch+=len(cre_areas[c])-before
            if a[0] in ('StartCutScene','StartCutSceneEx') and a[2]:
                c=a[2].upper(); before=len(script_areas[c]); script_areas[c]|=ars; ch+=len(script_areas[c])-before
    for dl,cs in spk.items():
        for c in cs:
            if cre_areas.get(c):
                before=len(dA[dl]); dA[dl]|=cre_areas[c]; ch+=len(dA[dl])-before
    for n,p in DL.items():
        ars=dA.get(n)
        if not ars: continue
        for t in p['trans']:
            for m in CC.findall(t['act']):
                c=m.upper(); before=len(cre_areas[c]); cre_areas[c]|=ars; ch+=len(cre_areas[c])-before
            for m in CS.findall(t['act']):
                c=m.upper(); before=len(script_areas[c]); script_areas[c]|=ars; ch+=len(script_areas[c])-before
            if t['dlg'] and t['dlg']!=n and t['dlg'] in DL and not dA.get(t['dlg']) and not is_comp(n):
                before=len(dA[t['dlg']]); dA[t['dlg']]|=ars; ch+=len(dA[t['dlg']])-before
    print('проход',it,ch)
    if not ch: break
pickle.dump((dict(cre_areas),dict(script_areas),dict(dA),DL,B),open(WK('prop.pkl'),'wb'))
print('диалогов без области',sum(1 for n in DL if not dA.get(n)),'из',len(DL))
