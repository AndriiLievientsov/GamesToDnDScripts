# Быстрый просмотр диалогов: python dump_ru.py IMOEN2 IRENIC ...
import sys
from common import *
for n in sys.argv[1:]:
    p=DL.get(n.upper())
    if not p: print('нет',n); continue
    print(f'##### {n}')
    for i,s in enumerate(p['states']):
        t=ru(s['text']).replace('\n',' ')
        reps=[]
        for k in range(s['first'],s['first']+s['n']):
            tr=p['trans'][k]
            r=ru(tr['text']).replace('\n',' ')[:90] if tr['text'] is not None else ''
            nx='end' if tr['end'] else (f"{tr['dlg']}:{tr['state']}" if tr['dlg']!=n.upper() else str(tr['state']))
            reps.append(f'«{r}»→{nx}' if r else f'→{nx}')
        print(f'{i}: {t}  || '+' | '.join(reps))
