import os, sys, glob, pickle, json
C=os.path.expanduser("~/mnt/TTRPG novelization/01 Балдур Адаптация/_Конвейер/извлечение_BG3")
sys.path.insert(0,C)
from lsf import read_lsf, walk
from loca import read_loca
U=os.path.expanduser('~/mnt/Claude/BG3_распаковка')
ru=read_loca(U+'/loc/Localization/Russian/russian.loca')
obj={}
for f in glob.glob(U+'/gustav/**/RootTemplates/_merged.lsf',recursive=True):
    for n in walk(read_lsf(f)):
        if n['id']!='GameObjects': continue
        a=n['attrs']; k=a.get('MapKey')
        if not k: continue
        dn=a.get('DisplayName'); h=dn[1] if isinstance(dn,tuple) else ''
        obj[k]=dict(name=a.get('Name',''),type=a.get('Type',''),par=a.get('ParentTemplateId','') or a.get('TemplateName',''),ru=ru.get(h,''),icon=a.get('Icon',''),stats=a.get('Stats',''))
for k,o in obj.items():
    t=o['par']; s=0
    while (not o['icon'] or not o['ru']) and t in obj and s<8:
        if not o['icon']: o['icon']=obj[t]['icon']
        if not o['ru']: o['ru']=obj[t]['ru']
        t=obj[t]['par']; s+=1
pickle.dump(obj,open(os.path.expanduser('~/mnt/Claude/HB3/icons/items.pkl'),'wb'))
print(len(obj), sum(1 for o in obj.values() if o['icon']))
