import pickle,re,math
from idx import *
from game_profile import W as WK
def build():
    A={}
    for n in key.names('ARE'):
        try:
            if key.get(n,'ARE'): A[n]=area(n)
        except Exception as e: print('ARE пропущена',n,e)
    pickle.dump(A,open(WK('areas.pkl'),'wb'))
    Wm=wmp()
    lab={}
    for a,r in A.items():
        if a in Wm and Wm[a][1]!=0xffffffff and ru(Wm[a][1]): lab[a]=ru(Wm[a][1])
    for p,r in A.items():
        regs=r.get('regions',[])
        infos=[(nm,bb,s) for nm,t,bb,_,s in regs if t==1 and s not in (None,0xffffffff) and 0<len(ru(s))<70]
        for nm,t,bb,dst,_ in regs:
            if t!=2 or not dst or dst==p or dst in lab: continue
            cx,cy=(bb[0]+bb[2])/2,(bb[1]+bb[3])/2
            suf=re.sub(r'\D','',nm)
            best=None
            for inm,ibb,s in infos:
                if suf and re.sub(r'\D','',inm)==suf: best=(0,ru(s)); break
                ix,iy=(ibb[0]+ibb[2])/2,(ibb[1]+ibb[3])/2
                dd=math.hypot(ix-cx,iy-cy)
                if dd<250 and (best is None or dd<best[0]): best=(dd,ru(s))
            for x,y,s,_ in r['notes']:
                dd=math.hypot(x-cx,y-cy)
                if dd<250 and (best is None or dd<best[0]): best=(dd,ru(s))
            if best: lab[dst]=best[1].strip().strip('«»')
    pickle.dump(lab,open(WK('labels.pkl'),'wb'))
    return A,lab
if __name__=='__main__':
    A,lab=build()
    print('областей',len(A),'подписей',len(lab))
