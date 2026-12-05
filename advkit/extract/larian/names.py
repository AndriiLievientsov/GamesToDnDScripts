"""Карта UUID -> (Name, DisplayName handle) по шаблонам и персонажам уровней; RU/EN по .loca."""
import os, sys, json, glob, pickle
sys.path.insert(0, os.path.dirname(__file__))
from lsf import read_lsf, walk
from loca import read_loca
U = os.path.expanduser('~/mnt/Claude/BG3_распаковка')
def build():
    ru = read_loca(U+'/loc/Localization/Russian/russian.loca'); en = read_loca(U+'/loc/Localization/English/english.loca')
    obj = {}
    files = glob.glob(U+'/gustav/**/RootTemplates/_merged.lsf', recursive=True) + \
            glob.glob(U+'/gustav/**/Characters/**/*.lsf', recursive=True) + glob.glob(U+'/gustav/**/Items/**/*.lsf', recursive=True)
    for f in files:
        try: r = read_lsf(f)
        except Exception as e: print('ошибка', f, e, file=sys.stderr); continue
        lvl = f.split('/Levels/')[1].split('/')[0] if '/Levels/' in f else ('Globals' if 'Globals' in f else 'Templates')
        for n in walk(r):
            if n['id'] != 'GameObjects': continue
            a = n['attrs']; k = a.get('MapKey')
            if not k: continue
            dn = a.get('DisplayName'); h = dn[1] if isinstance(dn, tuple) else ''
            de = a.get('Description'); hd = de[1] if isinstance(de, tuple) else ''
            tl = a.get('TechnicalDescription'); 
            obj[k] = dict(name=a.get('Name',''), type=a.get('Type',''), tpl=a.get('TemplateName','') or a.get('ParentTemplateId',''),
                          ru=ru.get(h,''), en=en.get(h,''), dru=ru.get(hd,''), den=en.get(hd,''), level=lvl, h=h, hd=hd)
    # наследование имени от шаблона
    for k, o in obj.items():
        t = o['tpl']; seen = 0
        while not o['ru'] and t in obj and seen < 6:
            o['ru'], o['en'] = obj[t]['ru'], obj[t]['en']; t = obj[t]['tpl']; seen += 1
    pickle.dump(obj, open(U+'/names.pkl', 'wb'))
    return obj
if __name__ == '__main__':
    o = build(); print(len(o), sum(1 for v in o.values() if v['ru']))
