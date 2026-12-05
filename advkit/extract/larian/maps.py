"""Карты флагов, тегов и классов сложности -> maps.pkl. Инкрементально (по времени), запускать до 'готово'."""
import os, sys, glob, pickle, re, time
sys.path.insert(0, os.path.dirname(__file__))
from lsf import read_lsf
U = os.path.expanduser('~/mnt/Claude/BG3_распаковка')
P = U+'/maps.pkl'
M = pickle.load(open(P,'rb')) if os.path.exists(P) else dict(flags={}, tags={}, dc={}, seen=set())
M.setdefault('seen', set()); t0 = time.time(); left = 0
for kind in ('Flags', 'Tags'):
    for f in glob.glob(U+'/gustav/Public/*/%s/*.lsf' % kind):
        if f in M['seen']: continue
        if time.time() - t0 > 140: left += 1; continue
        try: a = read_lsf(f)[0]['attrs']; M[kind.lower()][a['UUID']] = a.get('Name','')
        except Exception: pass
        M['seen'].add(f)
for f in glob.glob(U+'/gustav/Public/*/DifficultyClasses/DifficultyClasses.lsx'):
    s = open(f, encoding='utf-8').read()
    for m in re.finditer(r'Difficulties" type="LSString" value="([^"]*)"/>\s*<attribute id="Name" type="LSString" value="([^"]*)"/>\s*<attribute id="UUID" type="guid" value="([^"]*)"', s):
        M['dc'][m.group(3)] = (m.group(1), m.group(2))
pickle.dump(M, open(P, 'wb'))
print(len(M['flags']), len(M['tags']), len(M['dc']), 'осталось', left, 'готово' if not left else '')
