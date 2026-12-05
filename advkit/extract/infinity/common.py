import pickle,re,collections
from idx import *
from game_profile import P, W as WK, OUT, LABEL
A=pickle.load(open(WK('areas.pkl'),'rb')); LAB=pickle.load(open(WK('labels.pkl'),'rb')); cre=pickle.load(open(WK('cre.pkl'),'rb'))
assign,spk,dlg_areas0,parent,ext2reg=pickle.load(open(WK('assign.pkl'),'rb'))
cre_areas,script_areas,dA,DL,B=pickle.load(open(WK('prop.pkl'),'rb'))
Wm=wmp()
MAN=P['man']; CITY=P['city']
def ext_label(e):
    if e in MAN: return MAN[e]
    if e in CITY:
        notes=[ru(s) for _,_,s,_ in A[e]['notes']][:4]
        return f'{P.get("city_name","город")}, квартал {e}'+(f' ({", ".join(notes)})' if notes else '')
    if e in LAB and len(LAB[e])<45 and not LAB[e].endswith('.'): return LAB[e]
    return f'Область {e}'
def area_label(a):
    if a in MAN: return MAN[a]
    if a in ext2reg: return ext_label(a)
    l=LAB.get(a)
    if l and (len(l)>45 or l.endswith('.') or l.endswith('!')): l=None
    p=parent.get(a)
    if p and p!=a:
        return (f'{l} — ' if l else 'интерьер — ')+ext_label(p)
    return l or a
def crename(c):
    v=cre.get(c)
    if not v: return c
    return f"{v['ru']} ({v['en']})" if v['en'] and v['en']!=v['ru'] else v['ru']
def safe(s): return re.sub(r'[\\/:*?"<>|«»]','',s).strip().replace(' ','_')[:60]
