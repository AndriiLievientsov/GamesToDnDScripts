"""Поиск по локализации: python lookup.py 'EN-подстрока' ... — точные короткие строки (имена) RU<->EN."""
import os, sys, pickle, collections
sys.path.insert(0, os.path.dirname(__file__))
from loca import read_loca
U = os.path.expanduser('~/mnt/Claude/BG3_распаковка'); C = U+'/loca_pair.pkl'
if os.path.exists(C): ru, en = pickle.load(open(C,'rb'))
else:
    ru = read_loca(U+'/loc/Localization/Russian/russian.loca'); en = read_loca(U+'/loc/Localization/English/english.loca'); pickle.dump((ru,en), open(C,'wb'))
mode = 'en'
for q in sys.argv[1:]:
    if q == '--ru': mode = 'ru'; continue
    src, dst = (en, ru) if mode == 'en' else (ru, en)
    c = collections.Counter()
    for k, v in src.items():
        if q.lower() in v.lower() and len(v) <= max(40, len(q)+25): c[(v, dst.get(k,''))] += 1
    print('==', q)
    for (a, b), n in c.most_common(8): print('  %3d  %s  ||  %s' % (n, a.replace('\n',' ')[:80], b.replace('\n',' ')[:80]))
